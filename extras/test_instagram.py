from io import BytesIO
import tempfile
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APITestCase

from extras.services.instagram import fetch_instagram_posts
from extras.models import InstagramPost


class InstagramFeedApiTests(APITestCase):
    def test_feed_is_public_and_limited_to_nine_posts(self) -> None:
        for index in range(10):
            InstagramPost.objects.create(
                insta_id=str(index),
                media_type="IMAGE",
                media_url=f"https://example.com/{index}.jpg",
                permalink=f"https://instagram.com/p/{index}/",
                timestamp=f"2026-01-{index + 1:02d}T00:00:00Z",
            )

        response = self.client.get(reverse("instagram-feed-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 9)
        self.assertEqual(response.data[0]["insta_id"], "9")


class InstagramFeedSyncApiTests(APITestCase):
    @patch("extras.views.fetch_instagram_posts")
    def test_sync_requires_staff_and_fetches_posts(self, mock_fetch: Mock) -> None:
        endpoint = reverse("instagram-feed-sync")
        mock_fetch.return_value = 3, []

        self.assertEqual(self.client.post(endpoint).status_code, 401)

        regular_user = get_user_model().objects.create_user(
            email="customer@example.com", password="strong-password-123"
        )
        self.client.force_authenticate(regular_user)
        self.assertEqual(self.client.post(endpoint).status_code, 403)

        admin_user = get_user_model().objects.create_user(
            email="staff@example.com",
            password="strong-password-123",
            is_staff=True,
        )
        self.client.force_authenticate(admin_user)
        response = self.client.post(endpoint)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["saved_count"], 3)
        mock_fetch.assert_called_once_with()


class InstagramSyncTests(TestCase):
    @override_settings(
        INSTAGRAM_SECRET="test-token",
        INSTAGRAM_ID="17841400000000000",
        INSTAGRAM_GRAPH_API_VERSION="v27.0",
    )
    @patch("extras.services.instagram.requests.get")
    def test_sync_saves_downloaded_image(self, mock_get: Mock) -> None:
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="red").save(image_buffer, format="JPEG")

        api_response = Mock()
        api_response.json.return_value = {
            "data": [
                {
                    "id": "post-1",
                    "media_type": "IMAGE",
                    "media_url": "https://example.com/image.jpg",
                    "like_count": 0,
                    "comments_count": 0,
                    "permalink": "https://instagram.com/p/post-1/",
                    "timestamp": "2026-01-01T12:00:00+0000",
                }
            ]
        }
        image_response = Mock()
        image_response.content = image_buffer.getvalue()
        mock_get.side_effect = [api_response, image_response]

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                saved, _ = fetch_instagram_posts()
                post = InstagramPost.objects.get(insta_id="post-1")

                self.assertEqual(saved, 1)
                self.assertTrue(post.postimage.name.endswith(".webp"))

    @override_settings(
        INSTAGRAM_SECRET="test-token",
        INSTAGRAM_ID="17841400000000000",
        INSTAGRAM_GRAPH_API_VERSION="v27.0",
    )
    @patch("extras.services.instagram.requests.get")
    def test_sync_creates_and_updates_posts(self, mock_get: Mock) -> None:
        mock_response = Mock()
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "post-1",
                    "caption": "Updated caption",
                    "media_type": "IMAGE",
                    "media_url": "https://example.com/image.jpg",
                    "permalink": "https://instagram.com/p/post-1/",
                    "timestamp": "2026-01-01T12:00:00+0000",
                }
            ]
        }
        mock_get.return_value = mock_response

        saved, _ = fetch_instagram_posts()

        self.assertEqual(saved, 1)
        self.assertEqual(
            InstagramPost.objects.get(insta_id="post-1").caption,
            "Updated caption",
        )
        mock_get.assert_called_once_with(
            "https://graph.facebook.com/v27.0/17841400000000000/media",
            params={
                "fields": (
                    "id,caption,media_type,media_url,thumbnail_url,"
                    "permalink,timestamp"
                ),
                "access_token": "test-token",
                "limit": 20,
            },
            timeout=15,
        )

    @override_settings(
        INSTAGRAM_SECRET="test-token",
        INSTAGRAM_ID="17841400000000000",
        INSTAGRAM_GRAPH_API_VERSION="v27.0",
    )
    @patch("extras.services.instagram.requests.get")
    def test_video_without_media_url_uses_thumbnail(self, mock_get: Mock) -> None:
        mock_response = Mock()
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "video-1",
                    "media_type": "VIDEO",
                    "media_url": None,
                    "thumbnail_url": "https://example.com/video-thumbnail.jpg",
                    "permalink": "https://instagram.com/p/video-1/",
                    "timestamp": "2026-01-01T12:00:00+0000",
                }
            ]
        }
        mock_get.return_value = mock_response

        saved, _ = fetch_instagram_posts()

        self.assertEqual(saved, 1)
        post = InstagramPost.objects.get(insta_id="video-1")
        self.assertEqual(
            post.media_url, "https://example.com/video-thumbnail.jpg"
        )

    @override_settings(
        INSTAGRAM_SECRET="test-token",
        INSTAGRAM_ID="17841400000000000",
        INSTAGRAM_GRAPH_API_VERSION="v27.0",
    )
    @patch("extras.services.instagram.requests.get")
    def test_video_is_cached_on_server(self, mock_get: Mock) -> None:
        api_response = Mock()
        api_response.json.return_value = {
            "data": [
                {
                    "id": "video-1",
                    "media_type": "VIDEO",
                    "media_url": "https://example.com/video.mp4",
                    "thumbnail_url": "https://example.com/video.jpg",
                    "like_count": 0,
                    "comments_count": 0,
                    "permalink": "https://instagram.com/p/video-1/",
                    "timestamp": "2026-01-01T12:00:00+0000",
                }
            ]
        }
        video_response = Mock()
        video_response.iter_content.return_value = [b"cached video"]
        mock_get.side_effect = [api_response, video_response, api_response]

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                saved, _ = fetch_instagram_posts()
                self.assertEqual(saved, 1)

                saved, _ = fetch_instagram_posts()
                post = InstagramPost.objects.get(insta_id="video-1")

                self.assertEqual(saved, 1)
                self.assertTrue(post.video.name)
                with post.video.open("rb") as cached_video:
                    self.assertEqual(cached_video.read(), b"cached video")

        self.assertEqual(mock_get.call_count, 3)
        self.assertEqual(
            mock_get.call_args_list[1].args,
            ("https://example.com/video.mp4",),
        )

    @override_settings(
        INSTAGRAM_SECRET="test-token",
        INSTAGRAM_ID="17841400000000000",
        INSTAGRAM_GRAPH_API_VERSION="v27.0",
    )
    @patch("extras.services.instagram.requests.get")
    def test_sync_keeps_only_the_20_newest_posts(self, mock_get: Mock) -> None:
        api_response = Mock()
        api_response.json.return_value = {
            "data": [
                {
                    "id": f"post-{day}",
                    "media_type": "IMAGE",
                    "media_url": f"https://example.com/{day}.jpg",
                    "permalink": f"https://instagram.com/p/post-{day}/",
                    "timestamp": f"2026-01-{day:02d}T12:00:00+0000",
                }
                for day in range(1, 22)
            ]
        }
        mock_get.return_value = api_response
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                old_post = InstagramPost.objects.create(
                    insta_id="old-video",
                    media_type="VIDEO",
                    media_url="https://example.com/old.mp4",
                    permalink="https://instagram.com/p/old-video/",
                    timestamp="2025-12-31T12:00:00+0000",
                )
                old_post.video.save("old-video.mp4", ContentFile(b"old video"))
                old_video_name = old_post.video.name

                saved, _ = fetch_instagram_posts(limit=30)

                self.assertEqual(saved, 21)
                self.assertEqual(InstagramPost.objects.count(), 20)
                self.assertFalse(
                    InstagramPost.objects.filter(insta_id="old-video").exists()
                )
                self.assertFalse(default_storage.exists(old_video_name))
                self.assertFalse(
                    InstagramPost.objects.filter(insta_id="post-1").exists()
                )
                self.assertTrue(
                    InstagramPost.objects.filter(insta_id="post-21").exists()
                )
        self.assertEqual(mock_get.call_args.kwargs["params"]["limit"], 20)
