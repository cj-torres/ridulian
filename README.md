# Ridulian Search

Search the meaning of documents from **Files** (Nemo) on Linux Mint Cinnamon. Ridulian is a document-search fork of Mesa that uses Semantic Engine to index and retrieve passages. LOA Semantic queries the same index through MCP, and InferenceD runs the embedding model. Its name comes from the ridulian crystal paper on which Leto II’s journals were preserved. [Mesa lineage](UPSTREAM.md) · [Frank Herbert’s opening to *God Emperor of Dune*](https://www.penguinrandomhouseretail.com/book/?isbn=9780593098257)

## Use in Files

Open a local folder in Nemo and expand **Search by meaning…**. You can also use the context menu on a folder or its background. Enter a phrase describing what you remember. Each result identifies an existing file and gives its strongest matching passage among the retrieved results. Open the file or its containing directory. Searching reads the index. Choose **Index this folder** when you want to add documents or refresh changed ones.

The first release indexes text and common document formats such as Markdown, PDF, HTML, Word, EPUB and email. Discovery skips hidden entries, symbolic links, filesystem boundaries and recognized dependency and cache trees. Each indexing pass examines up to 4,096 entries, traverses six directory levels and submits up to 64 documents, with limits of 8 MiB per source and 64 MiB combined. The window reports incomplete coverage and file-level errors. For a large tree, select smaller subfolders and index each. Unchanged document bytes under the same embedding profile can reuse the existing index. Changed sources with existing manual tags require explicit reconciliation. Search checks that the returned file still has the indexed content.

## Required backend

Ridulian calls `semantic-engine` directly. Install the standalone engine wheel in the Python environment you use with InferenceD, or use the engine packaged in the matching LOA workspace release. Supply the registered embedding model, its matching tokenizer assets and the InferenceD socket. Run `semantic-engine status` to inspect the selected document backend and model.

For a Qdrant document index, choose a namespace on your local Qdrant server and run `semantic-engine register-qdrant --url http://127.0.0.1:6333 --namespace ridulian`. To use a SQLite file for documents on a fresh installation, run `semantic-engine register-db /absolute/path/to/semantic.sqlite3`. The engine keeps existing SQLite registrations usable. When Qdrant is already selected for documents, `register-db` registers the SQLite file used for named collections such as Sapho’s. Add `--use-for-documents` to switch document searches to that file. Selecting a backend leaves the documents already indexed in the other backend there. Use **Index this folder** to populate the selected index.

Set `RIDULIAN_SEMANTIC_ENGINE` to the absolute path of an engine launcher to select it explicitly. Existing `RIDULIAN_LOA_SEMANTIC` settings remain valid when the new variable is unset. By default Ridulian looks for `semantic-engine` in the parent workspace, on PATH and in the ordinary-user LOA installation, then tries the older `loa-semantic` launcher. Set `RIDULIAN_SEMANTIC_CONFIG` to the same registration file used by LOA MCP if you use a custom configuration. LOA MCP reads `semantic.ini` beside its `workspace.json`; the CLI accepts `--config /path/to/semantic.ini` before the subcommand.

The local release includes `loa-workspace-semantic-engine-local.tar.gz`. Extract it into a folder of your choice. To try the bundled version alongside an existing installation, set `RIDULIAN_SEMANTIC_ENGINE` to the absolute path of `loa-workspace-semantic-engine/semantic/semantic-engine` in the desktop application's environment. The corresponding Mentat backend override is `MENTAT_LOA_CLI`, pointing to `loa-workspace-semantic-engine/loa-cli`. Use the ordinary-user workspace `install.py` to stage a normal versioned release.

```sh
python3 package.py
/usr/bin/python3 search_window.py -- "/path/to/chosen folder"
python3 index_folder.py -- "/path/to/chosen folder"
```

Open `dist/ridulian_0.2.0_all.deb` in Mint’s package installer to add the Files integration. For model clients, LOA exposes `loa_semantic_search_passages`. Supply the configured location ID, a folder relative to it, a query and a result limit. That search uses LOA’s existing read permissions and the same model-bound passage index. Sapho’s reviewed thoughts remain in its own named collection.

The companion local source release is a Git bundle. Clone it with `git clone /path/to/ridulian-0.2.0.bundle ridulian`. The checked-out Ridulian commit descends from the included Mesa v0.1.3 tag. The fork can be worked on independently of the LOA workspace.
