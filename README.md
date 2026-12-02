# Ridulian Search

Search the meaning of documents from **Files** (Nemo) on Linux Mint Cinnamon. Ridulian is a document-search fork of Mesa that uses LOA Semantic’s existing index and InferenceD’s embedding models. Its name comes from the ridulian crystal paper on which Leto II’s journals were preserved. [Mesa lineage](UPSTREAM.md) · [Frank Herbert’s opening to *God Emperor of Dune*](https://www.penguinrandomhouseretail.com/book/?isbn=9780593098257)

## Use in Files

Open a local folder in Nemo and expand **Search by meaning…**. You can also use the context menu on a folder or its background. Enter a phrase describing what you remember. Each result identifies an existing file and gives its strongest matching passage among the retrieved results. Open the file or its containing directory. Searching reads the index. Choose **Index this folder** when you want to add documents or refresh changed ones.

The first release indexes text and common document formats such as Markdown, PDF, HTML, Word, EPUB and email. Discovery skips hidden entries, symbolic links, filesystem boundaries and recognized dependency and cache trees. Each indexing pass examines up to 4,096 entries, traverses six directory levels and submits up to 64 documents, with limits of 8 MiB per source and 64 MiB combined. The window reports incomplete coverage and file-level errors. For a large tree, select smaller subfolders and index each. Unchanged document bytes under the same embedding profile can reuse the existing index. Changed sources with existing manual tags require explicit reconciliation. Search checks that the returned file still has the indexed content.

## Required backend

Install or select the LOA Semantic CLI version with `search --folder` and `ingest --folder-identity --if-changed` from the matching LOA workspace. It requires the registered SQLite database, selected embedding model/tokenizer and InferenceD socket used by LOA. The LOA workspace’s ordinary-user installer releases the CLI and MCP server together. In a checkout, the integration also works with the workspace’s own `loa-semantic` launcher. Run `loa-semantic status` to see the registered database and profile. If this is a new installation, use `loa-semantic register-db /absolute/path/to/semantic.sqlite3` to initialize the index.

The file-manager package uses `RIDULIAN_LOA_SEMANTIC` when set to the absolute path of a launcher. Otherwise it checks the parent workspace, PATH and the ordinary-user LOA installation. `RIDULIAN_SEMANTIC_CONFIG` can select an alternate semantic registration for a session.

The local release also provides `loa-workspace-ridulian-local.tar.gz`, built with the workspace installer for this Mint machine. Extract it into a folder of your choice. To try the updated commands alongside an existing installation, set `RIDULIAN_LOA_SEMANTIC` to the extracted `loa-workspace-ridulian/semantic/loa-semantic` and `MENTAT_LOA_CLI` to the extracted `loa-workspace-ridulian/loa-cli` in the environment of the application you start. Both use the existing user configuration, InferenceD installation and LOA Python environment. To make the new tools the normal desktop defaults, release the updated LOA source with its usual ordinary-user `install.py`.

```sh
python3 package.py
/usr/bin/python3 search_window.py -- "/path/to/chosen folder"
python3 index_folder.py -- "/path/to/chosen folder"
```

Open `dist/ridulian_0.1.0_all.deb` in Mint’s package installer to add the Files integration. For model clients, LOA exposes `loa_semantic_search_passages`. Supply the configured location ID, a folder relative to it, a query and a result limit. That search uses LOA’s existing read permissions and the same model-bound passage index. Sapho’s reviewed thoughts remain in its own named collection.

The companion local source release is a Git bundle. Clone it with `git clone /path/to/ridulian-0.1.0.bundle ridulian`. The checked-out Ridulian commit descends from the included Mesa v0.1.3 tag. The fork can be worked on independently of the LOA workspace.
