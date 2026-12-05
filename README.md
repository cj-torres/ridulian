# Ridulian

Ridulian adds **Search by meaning** to Nemo, the Linux Mint Cinnamon file manager. Search for a phrase such as “who agreed to renew the lease?” to see matching passages and open their source files.

## Install on Linux Mint Cinnamon

Download the Ridulian 0.3.0 Nemo client and the Semantic Engine 0.3.1 directory-index service. The service package targets amd64 systems with systemd and Python 3.12 or newer. [Ridulian client release](https://github.com/cj-torres/ridulian/releases/tag/v0.3.0) · [Directory service release](https://github.com/cj-torres/semantic-engine/releases/tag/v0.3.1)

From the directory containing both downloads, run

```sh
sudo apt install ./ridulian-index_0.3.1_amd64.deb ./ridulian_0.3.0_all.deb
```

### Set up the embedding model

The index service uses the InferenceD instance of the desktop account running the search. If `harrier-0.6b` is already registered, use the supplied configuration and tokenizer.

For a fresh install, BGE-small provides English text retrieval on CPU. The setup guide covers starting InferenceD, registering BGE-small for each desktop account, copying its tokenizer to a shared location, and setting the model in `/etc/ridulian/index.ini`. Reindex your folders after changing models. [BGE-small setup for Files](https://github.com/cj-torres/semantic-engine/blob/main/OPERATIONS.md#use-bge-small-in-files)

## Search a folder

1. Reopen Files and navigate to a local folder. Expand **Search by meaning…** and select **Index this folder**. The folder context menu also opens the search window. Indexing extracts text from formats including Markdown, Word, PDF, EPUB and email.
2. Enter a phrase and select a result to read its matching passage or open the document.
3. Select **Index this folder** again after editing or adding files. For the standalone window, launch Ridulian from the applications menu or run `ridulian` in a terminal.

The directory service stores indexes under `/var/lib/ridulian` by default. On each query the service checks the requesting user’s directory and file permissions and verifies the live file contents before returning a passage. Removing a user’s access to a file removes that file from their next search. Searching inside a subfolder also finds eligible documents indexed from accessible ancestor folders.

Each scan examines up to 4,096 entries, descends six directory levels and submits up to 64 documents. Files must be at most 8 MiB each and total inputs at most 64 MiB. Discovery skips hidden entries, symlinks, mount boundaries and common dependency directories. If the window reports partial coverage, select a smaller subfolder and index it.

## Related projects

| Project | Role in a search |
| --- | --- |
| [Semantic Engine](https://github.com/cj-torres/semantic-engine) | Ridulian calls its directory CLI. The system broker authorizes access, indexes passages and ranks them using a private Qdrant database. |
| [InferenceD](https://github.com/cj-torres/inferenced) | Runs the embedding model for Semantic Engine over the desktop user’s Unix socket. |
| [LOA](https://github.com/cj-torres/LOA) | Exposes these directory indexes to MCP clients with the additional limits of the selected LOA workspace. The Nemo extension can run independently of LOA. |

## Build and test the client

```sh
git clone https://github.com/cj-torres/ridulian.git
cd ridulian
python3 package.py
/usr/bin/python3 -m unittest test_discovery test_window
```

The packager uses `dpkg-deb` and writes `dist/ridulian_0.3.0_all.deb`. The window tests use GTK 3, PyGObject, the Nemo 3.0 introspection library and a graphical display. They skip if GTK cannot open a display. To try the window from the checkout on a configured desktop, run `/usr/bin/python3 search_window.py`. For command-line indexing, use `python3 index_folder.py -- "/path/to/folder"`.

The installed CLI path is `/usr/lib/ridulian-index/semantic-engine`. Set `RIDULIAN_SEMANTIC_ENGINE` to the absolute path of a compatible CLI for development, or `RIDULIAN_INDEX_SOCKET` to an alternate broker socket. If the panel reports an unavailable service, check the socket with `systemctl status ridulian-index.socket`.

## Origins

Ridulian adapts Mesa’s folder-discovery rules from v0.1.3. Its name refers to the ridulian crystal paper used for Leto II’s journals in Frank Herbert’s *God Emperor of Dune*. [Mesa fork and upstream license](UPSTREAM.md)
