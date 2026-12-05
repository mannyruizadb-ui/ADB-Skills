# Packaging and selling

- The engine (SKILL.md, scripts/, references/) holds no client facts. Client facts live only in `clients/<name>/`.
- `python3 scripts/package.py` builds `seo-blog-writer.skill`: the engine plus the blank `_template`. Every real client folder is removed, and the build stops if any of a client's `leak_words` (in its config.json) is still found anywhere. Add new names, phones and domains to `leak_words` when you add a client.
- `python3 scripts/package.py --client <name>` also builds `seo-blog-writer-<name>.skill` with only that client, for installing on that client's own Claude account.
- Never ship one client's folder to another client.
