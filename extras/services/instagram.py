import re
import tempfile
from typing import BinaryIO
from urllib.parse import urlsplit

import requests
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files import File
from django.core.files.base import ContentFile
from django.utils.dateparse import parse_datetime

from extras.models import InstagramPost


MAX_CACHED_POSTS = 20


class InstagramAPIError(RuntimeError):
    """Raised when Instagram cannot return a usable media response."""


def _get_api_configuration() -> tuple[str, str, str]:
    token = settings.INSTAGRAM_SECRET
    if not token:
        raise ImproperlyConfigured(
            "Set INSTAGRAM_ACCESS_TOKEN to a Unified Login system-user access token."
        )

    account_id = settings.INSTAGRAM_ID
    if not account_id:
        raise ImproperlyConfigured(
            "Set INSTAGRAM_ACCOUNT_ID from /me/assigned_instagram_accounts."
        )

    api_version = settings.INSTAGRAM_GRAPH_API_VERSION
    if not re.fullmatch(r"v\d+\.\d+", api_version):
        raise ImproperlyConfigured("INSTAGRAM_GRAPH_API_VERSION is invalid.")
    if not account_id.isdecimal():
        raise ImproperlyConfigured("INSTAGRAM_ACCOUNT_ID must be numeric.")

    return token, account_id, api_version


def _fetch_media_items(
    token: str,
    account_id: str,
    api_version: str,
    limit: int,
) -> list:
    response = requests.get(
        f"https://graph.facebook.com/{api_version}/{account_id}/media",
        params={
            "fields": (
                "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp,like_count,comments_count"
            ),
            "access_token": token,
            "limit": limit,
        },
        timeout=15,
    )
    try:
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise InstagramAPIError("Instagram media request failed.") from exc
    except ValueError as exc:
        raise InstagramAPIError("Instagram returned invalid JSON.") from exc

    if payload.get("error"):
        message = payload["error"].get("message", "Instagram API error.")
        raise InstagramAPIError(message)

    media_items = payload.get("data")
    if not isinstance(media_items, list):
        raise InstagramAPIError("Instagram response did not contain media data.")

    return media_items


def _download_video(media_url: str) -> BinaryIO:
    if urlsplit(media_url).scheme != "https":
        raise InstagramAPIError("Instagram returned an invalid video URL.")

    video_file = tempfile.TemporaryFile()
    response = None
    try:
        response = requests.get(media_url, stream=True, timeout=30)
        response.raise_for_status()
        for chunk in response.iter_content(chunk_size=64 * 1024):
            if chunk:
                video_file.write(chunk)

        if video_file.tell() == 0:
            video_file.close()
            raise InstagramAPIError("Instagram returned an empty video.")

        video_file.seek(0)
        return video_file
    except requests.RequestException as exc:
        video_file.close()
        raise InstagramAPIError("Instagram video download failed.") from exc
    except InstagramAPIError:
        video_file.close()
        raise
    finally:
        if response is not None:
            response.close()


def _save_media_item(item: dict) -> bool:
    timestamp = parse_datetime(item.get("timestamp", ""))
    required_fields = ("id", "media_type", "permalink")
    if not all(item.get(field) for field in required_fields) or timestamp is None:
        raise InstagramAPIError("Instagram returned an incomplete media item.")

    media_url = item.get("media_url") or item.get("thumbnail_url")
    if not media_url:
        return False

    existing_post = InstagramPost.objects.filter(insta_id=item["id"]).first()
    video_file = None
    post_image = None
    filename = re.sub(r"[^A-Za-z0-9_-]", "_", item["id"])
    has_video_url = item["media_type"] == "VIDEO" and item.get("media_url")

    if has_video_url:
        if existing_post is None or not existing_post.video:
            video_file = _download_video(item["media_url"])
            post_image = _download_cover_image(item["thumbnail_url"], filename)
    else:
        post_image = _download_cover_image(media_url, filename)

    try:
        defaults = {
            "likes": item.get("like_count"),
            "comments": item.get("comments_count"),
            "caption": item.get("caption"),
            "media_type": item["media_type"],
            "media_url": media_url,
            "thumbnail_url": item.get("thumbnail_url"),
            "permalink": item["permalink"],
            "timestamp": timestamp,
        }
        if post_image is not None:
            defaults["postimage"] = post_image

        post, _ = InstagramPost.objects.update_or_create(
            insta_id=item["id"],
            defaults=defaults,
        )

        if video_file is not None:
            post.video.save(f"{filename}.mp4", File(video_file), save=True)
    finally:
        if video_file is not None:
            video_file.close()

    return True


def _prune_old_posts() -> None:
    old_posts = InstagramPost.objects.order_by("-timestamp", "-pk")[
        MAX_CACHED_POSTS:
    ]
    for post in old_posts:
        if post.video:
            post.video.delete(save=False)
        post.delete()

def _download_cover_image(media_url: str, filename: str) -> ContentFile:
    if urlsplit(media_url).scheme != "https":
        raise InstagramAPIError("Instagram returned an invalid media URL.")

    response = None
    try:
        response = requests.get(media_url, stream=True, timeout=15)
        response.raise_for_status()
        return ContentFile(response.content, name=f"{filename}.jpg")
    except requests.RequestException as exc:
        raise InstagramAPIError("Instagram media download failed.") from exc
    finally:
        if response is not None:
            response.close()

def fetch_instagram_posts(limit: int = MAX_CACHED_POSTS) -> tuple[int, list]:
    if limit < 1:
        raise ValueError("Instagram fetch limit must be positive.")

    token, account_id, api_version = _get_api_configuration()
    media_items = _fetch_media_items(
        token, account_id, api_version, min(limit, MAX_CACHED_POSTS)
    )
    saved = 0
    for item in media_items:
        if _save_media_item(item):
            saved += 1

    _prune_old_posts()
    return saved, media_items
