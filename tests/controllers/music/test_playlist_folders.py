"""
Integration tests for playlist folders.

A playlist folder is a named row that folders nest under (``parent_id``) and
that playlists point at (``folder_id``); the flat ``folder`` name stays as the
mirror of the folder's path. Uses a database-only MusicAssistant instance with
a real SQLite database in a temporary directory.
"""

from __future__ import annotations

import pytest
from music_assistant_models.errors import InvalidDataError, MediaNotFoundError
from music_assistant_models.media_items import Playlist, ProviderMapping

from music_assistant.controllers.music.media.playlists import PlaylistController
from music_assistant.mass import MusicAssistant


@pytest.fixture(scope="class", name="mass")
def mass_fixture(music_mass_class: MusicAssistant) -> MusicAssistant:
    """Return the class-scoped database-only Music Assistant fixture."""
    return music_mass_class


@pytest.fixture(scope="class")
async def playlist_ctrl(mass: MusicAssistant) -> PlaylistController:
    """Get the playlist controller from a running MusicAssistant instance."""
    return mass.music.playlists


def _playlist(name: str) -> Playlist:
    """Build a builtin playlist ready to be added to the library."""
    return Playlist(
        item_id=name,
        provider="builtin",
        name=name,
        provider_mappings={
            ProviderMapping(
                item_id=name,
                provider_domain="builtin",
                provider_instance="builtin",
                in_library=True,
            )
        },
        owner="Music Assistant",
        is_editable=True,
    )


async def test_folder_commands_are_registered(playlist_ctrl: PlaylistController) -> None:
    """The folder commands are exposed to clients."""
    for command in (
        "music/playlists/folders",
        "music/playlists/folder_names",
        "music/playlists/create_folder",
        "music/playlists/rename_folder",
        "music/playlists/move_folder",
        "music/playlists/delete_folder",
        "music/playlists/set_folder",
    ):
        assert command in playlist_ctrl.mass.command_handlers


async def test_create_folder_and_nest(playlist_ctrl: PlaylistController) -> None:
    """A folder created inside another carries its parent; the listing keeps both."""
    root = await playlist_ctrl.create_folder("Nuggets Tree")
    assert root.parent_id is None
    assert root.playlist_count == 0
    child = await playlist_ctrl.create_folder("Draft Tree", parent_id=root.item_id)
    assert child.parent_id == root.item_id

    folders = {f.item_id: f for f in await playlist_ctrl.folders()}
    assert folders[root.item_id].name == "Nuggets Tree"
    assert folders[root.item_id].parent_id is None
    assert folders[child.item_id].parent_id == root.item_id


async def test_set_folder_files_and_unfiles(playlist_ctrl: PlaylistController) -> None:
    """set_folder files a playlist under a nested folder, mirrors its path, and unfiles it."""
    root = await playlist_ctrl.create_folder("Roads")
    child = await playlist_ctrl.create_folder("2026", parent_id=root.item_id)
    created = await playlist_ctrl.add_item_to_library(_playlist("Road Mix"))

    filed = await playlist_ctrl.set_folder(created.item_id, child.item_id)
    assert filed.folder_id == child.item_id
    assert filed.folder == "Roads/2026"

    summaries = await playlist_ctrl.library_items(limit=1000)
    mine = next(item for item in summaries if item.item_id == created.item_id)
    assert mine.folder_id == child.item_id
    assert mine.folder == "Roads/2026"

    unfiled = await playlist_ctrl.set_folder(created.item_id, None)
    assert unfiled.folder_id is None
    assert unfiled.folder is None


async def test_rename_folder_rewrites_the_path_mirror(playlist_ctrl: PlaylistController) -> None:
    """Renaming a folder rewrites the mirrored path of every playlist filed under it."""
    parent = await playlist_ctrl.create_folder("Rename Parent")
    child = await playlist_ctrl.create_folder("Before", parent_id=parent.item_id)
    created = await playlist_ctrl.add_item_to_library(_playlist("Rename Mix"))
    await playlist_ctrl.set_folder(created.item_id, child.item_id)

    renamed = await playlist_ctrl.rename_folder(child.item_id, "After")
    assert renamed.name == "After"
    fetched = await playlist_ctrl.get_library_item(created.item_id)
    assert fetched.folder == "Rename Parent/After"
    assert fetched.folder_id == child.item_id


async def test_move_folder_reparents_and_refuses_a_cycle(
    playlist_ctrl: PlaylistController,
) -> None:
    """A folder moves under another, but never into itself or one of its descendants."""
    outer = await playlist_ctrl.create_folder("Move Outer")
    inner = await playlist_ctrl.create_folder("Move Inner", parent_id=outer.item_id)

    with pytest.raises(InvalidDataError):
        await playlist_ctrl.move_folder(outer.item_id, inner.item_id)

    moved = await playlist_ctrl.move_folder(inner.item_id)
    assert moved.parent_id is None
    back = await playlist_ctrl.move_folder(inner.item_id, outer.item_id)
    assert back.parent_id == outer.item_id

    with pytest.raises(MediaNotFoundError):
        await playlist_ctrl.move_folder(outer.item_id, 999999)


async def test_delete_folder_refuses_a_folder_in_use(playlist_ctrl: PlaylistController) -> None:
    """Deleting is only for empty folders: children or filed playlists are refused."""
    parent = await playlist_ctrl.create_folder("Del Parent")
    child = await playlist_ctrl.create_folder("Del Child", parent_id=parent.item_id)
    created = await playlist_ctrl.add_item_to_library(_playlist("Delete Mix"))

    with pytest.raises(InvalidDataError):
        await playlist_ctrl.delete_folder(parent.item_id)
    await playlist_ctrl.set_folder(created.item_id, child.item_id)
    with pytest.raises(InvalidDataError):
        await playlist_ctrl.delete_folder(child.item_id)

    await playlist_ctrl.set_folder(created.item_id, None)
    await playlist_ctrl.delete_folder(child.item_id)
    await playlist_ctrl.delete_folder(parent.item_id)
    remaining = {folder.item_id for folder in await playlist_ctrl.folders()}
    assert child.item_id not in remaining
    assert parent.item_id not in remaining
    with pytest.raises(MediaNotFoundError):
        await playlist_ctrl.delete_folder(child.item_id)


async def test_folder_name_rules(playlist_ctrl: PlaylistController) -> None:
    """Sibling names are unique ignoring case; blank names and slashes are refused."""
    first = await playlist_ctrl.create_folder("Dupe Folder")
    with pytest.raises(InvalidDataError):
        await playlist_ctrl.create_folder("dupe folder")
    other = await playlist_ctrl.create_folder("Dupe Parent")
    same_name_elsewhere = await playlist_ctrl.create_folder("Dupe Folder", parent_id=other.item_id)
    assert same_name_elsewhere.parent_id == other.item_id

    with pytest.raises(InvalidDataError):
        await playlist_ctrl.create_folder("   ")
    with pytest.raises(InvalidDataError):
        await playlist_ctrl.create_folder("a/b")
    with pytest.raises(InvalidDataError):
        await playlist_ctrl.rename_folder(first.item_id, "Dupe Folder/x")

    with pytest.raises(MediaNotFoundError):
        await playlist_ctrl.create_folder("Orphan", parent_id=999999)


async def test_listing_filters_by_folder_and_unfiled(playlist_ctrl: PlaylistController) -> None:
    """The listing narrows to a folder, to unfiled playlists, or by the mirrored path."""
    folder = await playlist_ctrl.create_folder("Filter Folder")
    filed = await playlist_ctrl.add_item_to_library(_playlist("Filter Filed"))
    unfiled = await playlist_ctrl.add_item_to_library(_playlist("Filter Unfiled"))
    await playlist_ctrl.set_folder(filed.item_id, folder.item_id)

    in_folder = await playlist_ctrl.library_items(folder_id=folder.item_id, limit=1000)
    assert filed.item_id in {item.item_id for item in in_folder}
    assert unfiled.item_id not in {item.item_id for item in in_folder}

    unfiled_items = await playlist_ctrl.library_items(unfiled=True, limit=1000)
    ids = {item.item_id for item in unfiled_items}
    assert unfiled.item_id in ids
    assert filed.item_id not in ids

    by_path = await playlist_ctrl.library_items(folder="Filter Folder", limit=1000)
    assert filed.item_id in {item.item_id for item in by_path}


async def test_folder_columns_are_indexed(playlist_ctrl: PlaylistController) -> None:
    """The playlist folder index and folder table index exist after setup and migrations."""
    rows = await playlist_ctrl.mass.music.database.get_rows_from_query(
        "SELECT name FROM sqlite_master WHERE type = 'index' "
        "AND name IN ('playlists_folder_idx', 'playlist_folders_parent_idx')",
        {},
        limit=0,
    )
    assert {row["name"] for row in rows} == {
        "playlists_folder_idx",
        "playlist_folders_parent_idx",
    }
