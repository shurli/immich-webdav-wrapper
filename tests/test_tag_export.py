from unittest.mock import Mock

from immich_webdav.webdav.provider import ImmichProvider


def test_disabled_tags():
    provider = object.__new__(ImmichProvider)
    provider._tag_prefixes = ()
    provider._client = Mock()
    assert provider._load_tags() == {}
    provider._client.list_tags.assert_not_called()


def test_tag_hierarchy_and_prefix_boundary():
    provider = object.__new__(ImmichProvider)
    provider._tag_prefixes = ("Share",)
    provider._excluded_file_types = frozenset({"png"})
    provider._client = Mock()
    provider._client.list_tags.return_value = [
        {"id": "1", "value": "Share/Trips/Italy"},
        {"id": "2", "value": "SharePrivate/Hidden"},
        {"id": "3", "value": "Share"},
    ]
    provider._client.get_tag_assets.return_value = [
        {"id": "a", "originalFileName": "photo.jpg", "type": "IMAGE"},
        {"id": "b", "originalFileName": "scan.png", "type": "IMAGE"},
    ]
    provider._client.get_asset_tag_ids.return_value = {"1"}
    tree = provider._load_tags()
    assert set(tree) == {"Trips"}
    italy = tree["Trips"]["children"]["Italy"]
    assert set(italy["processed_assets"]["all"]) == {"photo.jpg"}
    provider._client.get_tag_assets.assert_called_once_with("1")


def test_parent_does_not_collect_child_assets():
    provider = object.__new__(ImmichProvider)
    provider._tag_prefixes = ("Share",)
    provider._excluded_file_types = frozenset()
    provider._client = Mock()
    provider._client.list_tags.return_value = [
        {"id": "parent", "value": "Share/Trips"},
        {"id": "child", "value": "Share/Trips/Italy"},
    ]
    child = {"id": "a", "originalFileName": "child.jpg", "type": "IMAGE"}
    parent = {"id": "b", "originalFileName": "parent.jpg", "type": "IMAGE"}
    provider._client.get_tag_assets.side_effect = [[child, parent], [child]]
    provider._client.get_asset_tag_ids.side_effect = lambda aid: (
        {"child"} if aid == "a" else {"parent"}
    )
    tree = provider._load_tags()
    trips = tree["Trips"]
    assert set(trips["processed_assets"]["all"]) == {"parent.jpg"}
    assert set(trips["children"]["Italy"]["processed_assets"]["all"]) == {"child.jpg"}
    assert provider._client.get_asset_tag_ids.call_count == 2
