"""Tests for the HLS playlist and segment endpoints."""

import pytest
from django.urls import reverse

from video_app.models import Video

PLAYLIST_BODY = b'#EXTM3U\n000.ts\n'
SEGMENT_BODY = b'TS'


@pytest.fixture
def ready_video(make_video, media_root):
    """Return a processed video with a 480p playlist and one segment on disk."""
    video = make_video()
    Video.objects.filter(pk=video.pk).update(status=Video.Status.READY)
    rendition_dir = media_root / 'videos' / 'hls' / str(video.pk) / '480p'
    rendition_dir.mkdir(parents=True)
    (rendition_dir / 'index.m3u8').write_bytes(PLAYLIST_BODY)
    (rendition_dir / '000.ts').write_bytes(SEGMENT_BODY)
    return video


def playlist_url(video_id, resolution='480p'):
    """Return the playlist URL of a rendition."""
    return reverse('hls_playlist', kwargs={'movie_id': video_id, 'resolution': resolution})


def segment_url(video_id, segment='000.ts', resolution='480p'):
    """Return the segment URL without trailing slash, as requested by Hls.js."""
    return f'/api/video/{video_id}/{resolution}/{segment}'


def body_of(response):
    """Read the complete body of a streaming file response."""
    return b''.join(response.streaming_content)


def test_playlist_is_served(auth_client, ready_video):
    response = auth_client.get(playlist_url(ready_video.pk))
    assert response.status_code == 200
    assert response['Content-Type'] == 'application/vnd.apple.mpegurl'
    assert body_of(response) == PLAYLIST_BODY


@pytest.mark.parametrize('suffix', ['', '/'])
def test_segment_is_served_with_and_without_slash(auth_client, ready_video, suffix):
    response = auth_client.get(segment_url(ready_video.pk) + suffix)
    assert response.status_code == 200
    assert response['Content-Type'] == 'video/MP2T'
    assert body_of(response) == SEGMENT_BODY


def test_documented_segment_route_with_slash_resolves(ready_video):
    url = reverse('hls_segment', kwargs={'movie_id': ready_video.pk, 'resolution': '480p', 'segment': '000.ts'})
    assert url.startswith(f'/api/video/{ready_video.pk}/480p/000.ts')


@pytest.mark.parametrize('get_url', [playlist_url, segment_url])
def test_streaming_requires_cookie(api_client, ready_video, get_url):
    assert api_client.get(get_url(ready_video.pk)).status_code == 401


@pytest.mark.parametrize('get_url', [playlist_url, segment_url])
def test_unfinished_video_is_not_served(auth_client, ready_video, get_url):
    Video.objects.filter(pk=ready_video.pk).update(status=Video.Status.PROCESSING)
    assert auth_client.get(get_url(ready_video.pk)).status_code == 404


@pytest.mark.django_db
def test_unknown_video_returns_404(auth_client):
    assert auth_client.get(playlist_url(999)).status_code == 404


@pytest.mark.parametrize('resolution', ['4k', '720p'])
def test_unknown_or_missing_rendition_returns_404(auth_client, ready_video, resolution):
    assert auth_client.get(playlist_url(ready_video.pk, resolution)).status_code == 404
    assert auth_client.get(segment_url(ready_video.pk, resolution=resolution)).status_code == 404


@pytest.mark.parametrize('segment', ['001.ts', '000.mp4', 'abc.ts', 'index.m3u8.ts'])
def test_invalid_or_missing_segment_returns_404(auth_client, ready_video, segment):
    assert auth_client.get(segment_url(ready_video.pk, segment)).status_code == 404


@pytest.mark.parametrize('segment', ['..%2F..%2Fsecret.ts', '..%2F..%2F..%2Fsecret.ts', '../../../secret.ts'])
def test_path_traversal_is_blocked(auth_client, ready_video, media_root, segment):
    (media_root / 'videos' / 'secret.ts').write_bytes(b'SECRET')
    response = auth_client.get(segment_url(ready_video.pk, segment))
    assert response.status_code == 404
    assert b'SECRET' not in response.content
