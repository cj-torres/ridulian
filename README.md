# Ridulian Search

Search the meaning of documents from **Files** (Nemo) on Linux Mint Cinnamon. Ridulian is a document-search fork of Mesa that uses Semantic Engine to index and retrieve passages. The Ridulian Index system service stores a Qdrant collection for each indexed directory. InferenceD runs the embedding model. Its name comes from the ridulian crystal paper on which Leto II’s journals were preserved. [Mesa lineage](UPSTREAM.md) · [Frank Herbert’s opening to *God Emperor of Dune*](https://www.penguinrandomhouseretail.com/book/?isbn=9780593098257)

## Use in Files

Open a local folder in Nemo and expand **Search by meaning…**. You can also use the context menu on a folder or its background. Enter a phrase describing what you remember. Each result identifies an existing file and gives its strongest matching passage among the retrieved results. Open the file or its containing directory. Open **Ridulian** from the application menu or run `ridulian` to start in your home directory, then use the folder selector to switch directories. Searching reads the index. Choose **Index this folder** when you want to add documents or refresh changed ones.

The first release indexes text and common document formats such as Markdown, PDF, HTML, Word, EPUB and email. Discovery skips hidden entries, symbolic links, filesystem boundaries and recognized dependency and cache trees. Each indexing pass examines up to 4,096 entries, traverses six directory levels and submits up to 64 documents, with limits of 8 MiB per source and 64 MiB combined. The window reports incomplete coverage and file-level errors. For a large tree, select smaller subfolders and index each. Unchanged document bytes under the same embedding profile can reuse the existing index. Search checks that the returned file still has the indexed content.

## Installation and storage

Install both local packages on the Cinnamon desktop with `sudo apt install ./ridulian-index_*_amd64.deb ./ridulian_0.3.0_all.deb`. Close and reopen Files after installing its extension. The system service owns the Qdrant database. Each person uses their normal Linux login to index and search. Select **Index this folder** in each directory you want to index. Searching a subfolder also finds eligible files indexed from its parent directories.

The directory service checks the requesting user's present access to the folder and each document before returning passages. Grants, revocations, changed files and deleted files are evaluated on the next search. The daemon keeps its Qdrant credentials and storage separate from users' Sapho collections. Earlier personal indexes can be populated in the directory service by indexing the source folders again.

`RIDULIAN_SEMANTIC_ENGINE` selects an alternate absolute CLI path. The CLI must support `directory-status`, `directory-ingest` and `directory-search`. `RIDULIAN_INDEX_SOCKET` selects a different broker socket for development. The package uses the system CLI at `/usr/lib/ridulian-index/semantic-engine` by default. A missing service is reported in the panel.

```sh
python3 package.py
/usr/bin/python3 search_window.py
python3 index_folder.py -- "/path/to/chosen folder"
```

Clone the independent fork with `git clone /path/to/ridulian-0.3.0.bundle ridulian`. The release descends from the included Mesa v0.1.3 tag.
