# Novel Automation Workflow

The end-to-end automation pipeline used to publish English short-story
collections and serials under the StarlightSaga brand: manuscript assembly,
EPUB/PDF building, cover generation, KDP metadata, and short-video promo
assets. Built for a one-person publishing operation where every repetitive
step is scripted.

## Pipeline

1. **Assemble** — `tools/assemble_collection.py` merges edited story files
   into a collection manuscript with front/back matter.
2. **Build books** — `tools/build_book.py` (PDF interior),
   `tools/build_epubs.py` (EPUB 3 for KDP/Kobo/Google Play).
3. **Covers** — `tools/make_covers.py` renders ebook + paperback covers.
4. **Metadata** — `tools/build_kdp_metadata.py` generates listing metadata
   (title, subtitle, keywords, categories, description) as structured files.
5. **Promo** — `tools/build_promo_video.py` builds vertical short-video
   assets (slideshow + narration timing) for TikTok/Shorts/Reels.

See `docs/workflow.md` for the full operating procedure, including the
promo-first publishing loop (social post -> email funnel -> site free
section -> store) and contest-hold rules for unpublished work.

Manuscripts, covers of commercial titles, and all account credentials are
excluded. Scripts read paths/keys from environment variables; see
`examples/config.example.env`.

## Roadmap

- [ ] Unified CLI (`novel build`, `novel promo`)
- [ ] Metadata validation against store rules
- [ ] Reading-time and hook scoring for promo selection

## License

MIT
