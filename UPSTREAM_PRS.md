# Upstream-ready PR write-ups — `kiwipaulrob/server`

Comprehensive notes for the Music Assistant feature branches kept in this fork.
Each branch is rebased on current upstream and tested; nothing has been pushed upstream.
The same write-ups were used for the (now closed) draft PRs listed beside each entry.

**Status (2027-01-01):** branches rebased onto upstream (server dev 910ac707d); the lint/CI findings
seen on the closed draft PRs were fixed on the branches (ruff format/imports, mypy test
typing, `check_method_order`, regenerated `en.json`, the duplicated artist-bio template).
Server branches that use new model fields stay red on upstream CI until the companion
models PR merges first (CI installs the released models package, not the branch).

---

## 1. Report when the calling user liked an item

- **Branch:** `feat/favorite-date-server`
- **pr 9631 (closed draft)**

## What does this implement/fix?

Reports when the calling user liked an item: `date_favorited` is selected beside the favorite state (in full items and summary listings alike), through a `_favorite_date_query()` sibling of `_favorite_query()`.

The favorites store already stamps every like with the moment it was set — and library listings already sort by that moment (`FAVORITE_TIMESTAMP`) — but it was never returned on the item, so no client could show "liked since …".

**Companion model PR:** music-assistant/models#560 (`date_favorited` on `MediaItem`).
**Companion frontend PR:** `music-assistant/frontend` — "Show a liked item's favourite date".

## How to review

- `controllers/music/media/base.py` — `_favorite_date_query()` (same SQL shape as `_favorite_query()`), included in the collection query and the summary columns; the row parser turns the timestamp into a UTC datetime only when the row is liked.
- `controllers/music/media/{tracks,albums,audiobooks,genres}.py` — the attribute reaches the full items those controllers build.
- `tests/controllers/music/test_favorites.py` — liked/unliked round-trip, summary vs full item, no leak to other users.

## Types of changes

- [x] New feature (non-breaking change which adds functionality) — `new-feature`

## Checklist

- [x] The code change is tested and works locally.
- [x] `pre-commit run --all-files` passes.
- [x] `pytest` passes, and tests have been added/updated under `tests/` where applicable.
- [x] For changes to shared models, the companion PR in `music-assistant/models` is linked.
- [x] For changes affecting the UI, the companion PR in `music-assistant/frontend` is linked.
- [x] I have read and complied with the project's [AI Policy](https://github.com/music-assistant/.github/blob/main/AI_POLICY.md) for any AI-assisted contributions.

## Testing

```
pytest tests/controllers/music/test_favorites.py -q
```
22 passed.

---

## 2. File library playlists under a folder name

- **Branch:** `feat/playlist-folders-server`
- **pr 9632 (closed draft)**

## What does this implement/fix?

Lets Music Assistant's own library playlists be filed under a folder name, and exposes the folders:

1. **Storage** — `playlists.folder` column (migration), nullable free text; `None` means unfiled.
2. **Library API** — `folder` on the playlist listing (plus a filter for the unfiled listing).
3. **Browse** — a `Playlist folders` entry in the Browse root (`playlist_folders://`): one folder per name in use, opening on the playlists filed under it, plus an "Unfiled" entry.

**Companion model PR:** music-assistant/models#561 (`folder` on `Playlist`).
**Companion frontend PR:** `music-assistant/frontend` — playlist folder filter + manage-by-folder.

## How to review

- `controllers/music/migrations.py`, `controllers/music/database.py` — the `folder` column and its migration.
- `controllers/music/media/playlists.py` — read/write `folder`, `folder_names()`, `library_items(folder=...)`.
- `controllers/music/controller.py` — browse root entry and `_browse_playlist_folders()` (URL-quoted sub-path, `__unfiled__`).
- `constants.py` (browse scheme + translation keys), `strings.json` — new labels.
- `tests/controllers/music/test_browse_listing.py`, `test_playlists.py`.

## Types of changes

- [x] New feature (non-breaking change which adds functionality) — `new-feature`

## Checklist

- [x] The code change is tested and works locally.
- [x] `pre-commit run --all-files` passes.
- [x] `pytest` passes, and tests have been added/updated under `tests/` where applicable.
- [x] For changes to shared models, the companion PR in `music-assistant/models` is linked.
- [x] For changes affecting the UI, the companion PR in `music-assistant/frontend` is linked.
- [x] I have read and complied with the project's [AI Policy](https://github.com/music-assistant/.github/blob/main/AI_POLICY.md) for any AI-assisted contributions.

## Testing

```
pytest tests/controllers/music/test_browse_listing.py tests/controllers/music/test_playlists.py -q
```
28 passed.

---

## 3. Add music/playlists/track_playlists reverse lookup

- **Branch:** `feat/pr2-playlists-upstream`
- **pr 9633 (closed draft)**

## What does this implement/fix?

Adds a reverse lookup — "which library playlists contain this track?" — as the API command `music/playlists/track_playlists`. Powers the track page's "In your playlists" row.

The answer comes from a library-owned membership index (`playlist_track_membership`, filled while playlists are read), not by fetching every provider playlist live, so it is cheap and quota-safe. Inaccessible playlists are skipped (never leaked), and playlists unavailable on any provider are skipped too.

## How to review

- `controllers/music/media/playlists.py` — `track_playlists()` (matches both provider item ids and the library id) and the membership table maintenance on playlist reads.
- `controllers/music/database.py` + `controllers/music/migrations.py` — the membership table and its indexes.
- `controllers/music/constants.py`, `constants.py` — the new DB table constant.
- `tests/controllers/music/test_playlist_tracks.py` — matching by provider id, invisibility, unavailable playlists.

## Types of changes

- [x] New feature (non-breaking change which adds functionality) — `new-feature`

## Checklist

- [x] The code change is tested and works locally.
- [x] `pre-commit run --all-files` passes.
- [x] `pytest` passes, and tests have been added/updated under `tests/` where applicable.
- [x] For changes to shared models, the companion PR in `music-assistant/models` is linked (none needed).
- [x] For changes affecting the UI, the companion PR in `music-assistant/frontend` is linked (`In your playlists` row).
- [x] I have read and complied with the project's [AI Policy](https://github.com/music-assistant/.github/blob/main/AI_POLICY.md) for any AI-assisted contributions.

## Testing

```
pytest tests/controllers/music/test_playlist_tracks.py -q
```
32 passed.

---

## 4. Read work, composer and tempo tags on music tracks

- **Branch:** `feat/pr4-tags-upstream`
- **pr 9634 (closed draft)**

## What does this implement/fix?

Reads the `work`, `composer` and `tempo` tags from music files, so the library gets them alongside the other track metadata (MusicBrainz work ids, composers, BPM).

## How to review

- `helpers/tags.py` — the readers (and the mapping into the metadata parser).
- `providers/filesystem_local/__init__.py` — passes them through for local files.
- `tests/helpers/test_tags.py`, `tests/providers/filesystem_local/test_ratings.py`.

## Types of changes

- [x] Enhancement to an existing feature — `enhancement`

## Checklist

- [x] The code change is tested and works locally.
- [x] `pre-commit run --all-files` passes.
- [x] `pytest` passes, and tests have been added/updated under `tests/` where applicable.
- [x] I have read and complied with the project's [AI Policy](https://github.com/music-assistant/.github/blob/main/AI_POLICY.md) for any AI-assisted contributions.

## Testing

```
pytest tests/helpers/test_tags.py -q
```
230 passed (one pre-existing environment failure: `test_write_replaygain_track_gain_read_only` also fails on upstream/dev when run as root).

---

## 5. Add metadata bounds to smart playlist rules

- **Branch:** `feat/smart-metadata-server`
- **pr 9635 (closed draft)**

## What does this implement/fix?

Adds metadata-based bounds to smart playlist rules (e.g. rating / favourite-related fields), extending the rule helpers used by the smart playlist provider.

## How to review

- `providers/smart_playlist/helpers.py` + `__init__.py` — the new rule fields and how they are evaluated in the Python-side rule pass.
- `controllers/music/favorites.py` — the favorites-side field it reads.
- `tests/providers/smart_playlist/test_smart_playlist.py`.

## Types of changes

- [x] Enhancement to an existing feature — `enhancement`

## Checklist

- [x] The code change is tested and works locally.
- [x] `pre-commit run --all-files` passes.
- [x] `pytest` passes, and tests have been added/updated under `tests/` where applicable.
- [x] For changes affecting the UI, the companion PR in `music-assistant/frontend` is linked (smart playlist builder rules).
- [x] I have read and complied with the project's [AI Policy](https://github.com/music-assistant/.github/blob/main/AI_POLICY.md) for any AI-assisted contributions.

## Testing

```
pytest tests/providers/smart_playlist/test_smart_playlist.py -q
```
178 passed.

---

## 6. Report a library track's stored play count

- **Branch:** `feat/track-play-count-server`
- **pr 9636 (closed draft)**

## What does this implement/fix?

Reports a library track's stored play count: every full item carries `play_count` from the library row, and a copy fetched from a provider shows the count of its library twin (instead of a meaningless zero). Summaries never carry it (`None`, omitted from the payload).

**Companion model PR:** music-assistant/models#562 (`play_count` on the item model).
**Companion frontend PR:** `music-assistant/frontend` — show play counts (tracks, album/artist/playlist pages).

## How to review

- `controllers/music/media/base.py` — the `play_count` select (already existed for sorting), the row parser setting it on full items only, and the provider-copy stamping in `get_item`.
- `tests/controllers/music/test_play_count.py`, `tests/controllers/music/test_tracks.py`.

## Types of changes

- [x] New feature (non-breaking change which adds functionality) — `new-feature`

## Checklist

- [x] The code change is tested and works locally.
- [x] `pre-commit run --all-files` passes.
- [x] `pytest` passes, and tests have been added/updated under `tests/` where applicable.
- [x] For changes to shared models, the companion PR in `music-assistant/models` is linked.
- [x] For changes affecting the UI, the companion PR in `music-assistant/frontend` is linked.
- [x] I have read and complied with the project's [AI Policy](https://github.com/music-assistant/.github/blob/main/AI_POLICY.md) for any AI-assisted contributions.

## Testing

```
pytest tests/controllers/music/test_play_count.py tests/controllers/music/test_tracks.py -q
```
130 passed.

---

## 7. Count track skips in the library

- **Branch:** `feat/track-skip-count-server`
- **pr 9637 (closed draft)**

## What does this implement/fix?

Counts track skips in the library: a skip is a hearing that started in earnest and was abandoned before halfway.

- At least the 5 s anti-bounce floor, under 50 % played, not the current item, music tracks only (spoken word / radio / audio sources never skip).
- Increments `tracks.skip_count` (migration, schema 78) and nothing else — no play credit, no `last_played`, no resume progress.
- A `last_counted_skip` guard (mirroring the play guard) keeps the end-of-queue double report from counting twice.

**Companion model PR:** `music-assistant/models` — `skip_count` on full media items.

## How to review

- `controllers/player_queues/playback_tracker.py` — `_judge_play()` classifies the skip; `_record_play()` credits it via `mark_item_skipped()`; `_should_count_skip()` dedupes.
- `controllers/music/controller.py` — `mark_item_skipped()` resolves the library twin and increments the counter, then signals `MEDIA_ITEM_UPDATED`.
- `controllers/music/media/base.py` — `skip_count` in the collection query, provider copy stamping, and the merge sums the counts.
- `controllers/music/{database,migrations}.py`, `controllers/music/constants.py` — column + migration (schema 78).
- `controllers/player_queues/state.py` — `last_counted_skip` field.
- `tests/controllers/player_queues/test_skip_classification.py` — 6 tests.

## Types of changes

- [x] New feature (non-breaking change which adds functionality) — `new-feature`

## Checklist

- [x] The code change is tested and works locally.
- [x] `pre-commit run --all-files` passes.
- [x] `pytest` passes, and tests have been added/updated under `tests/` where applicable.
- [x] For changes to shared models, the companion PR in `music-assistant/models` is linked.
- [x] I have read and complied with the project's [AI Policy](https://github.com/music-assistant/.github/blob/main/AI_POLICY.md) for any AI-assisted contributions.

## Testing

```
pytest tests/controllers/player_queues/test_skip_classification.py -q
```
6 passed.

---

## 8. Store a per-user star rating beside the favorite state

- **Branch:** `feat/user-rating-server`
- **pr 9638 (closed draft)**

## What does this implement/fix?

Stores a per-user star rating beside the favourite state and exposes `music/ratings/set_item`:

- `rating` column on the `favorites` table (migration, schema 78) — a per-user rating, half-star steps 0.5–5.0, normalized in the store.
- Clearing leaves an explicit NULL row so the source rating applies again.
- Full items and summaries carry the caller's rating (`user_rating`), replacing the source rating in the metadata blob only when the user holds one.
- `FavoriteUpdate` events carry the new `rating` so clients update live.

**Companion model PR:** `music-assistant/models` — `FavoriteUpdate.rating`.
**Companion frontend PR:** `music-assistant/frontend` — show and set star ratings.

## How to review

- `helpers/rating.py` — normalization (half-star steps, range).
- `controllers/music/favorites.py` — storing the rating next to the favorite.
- `controllers/music/controller.py` — `music/ratings/set_item` command.
- `controllers/music/media/base.py` — `_rating_query()`, item parsing, event emission.
- `controllers/music/migrations.py` — schema 78 migration.
- `tests/controllers/music/test_favorites.py`, `test_music_migrations.py`.

## Types of changes

- [x] New feature (non-breaking change which adds functionality) — `new-feature`

## Checklist

- [x] The code change is tested and works locally.
- [x] `pre-commit run --all-files` passes.
- [x] `pytest` passes, and tests have been added/updated under `tests/` where applicable.
- [x] For changes to shared models, the companion PR in `music-assistant/models` is linked.
- [x] For changes affecting the UI, the companion PR in `music-assistant/frontend` is linked.
- [x] I have read and complied with the project's [AI Policy](https://github.com/music-assistant/.github/blob/main/AI_POLICY.md) for any AI-assisted contributions.

## Testing

```
pytest tests/controllers/music/test_favorites.py tests/controllers/music/test_music_migrations.py -q
```
65 passed.
