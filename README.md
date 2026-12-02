# Ridulian

Ridulian adds **Search by meaning** to Files (Nemo) on Linux Mint Cinnamon. If you remember discussing an orchard lease but forget the filename, search the folder for “who agreed to renew the lease?” Ridulian shows the matching passages and lets you open the file or its containing directory.

## Install on Linux Mint Cinnamon

Download the Ridulian 0.3.0 Nemo client and the Semantic Engine 0.3.1 directory-index service. The service package targets amd64 systems with systemd and Python 3.12 or newer. [Ridulian client release](https://github.com/cj-torres/ridulian/releases/tag/v0.3.0) · [Directory service release](https://github.com/cj-torres/semantic-engine/releases/tag/v0.3.1)

From the directory containing both downloads, run

```sh
sudo apt install ./ridulian-index_0.3.1_amd64.deb ./ridulian_0.3.0_all.deb
```

### Set up the embedding model

The directory service requests embeddings from each desktop user’s InferenceD. If you already have the default `harrier-0.6b` profile registered, the service ships its tokenizer. For a new installation, the steps below use BGE-small, an English retrieval model available from InferenceD’s CPU catalog.

Install and start InferenceD under the desktop account that will search. Open a shell in the InferenceD source checkout, using the same virtual environment you installed the daemon into. The example uses the default install location. [InferenceD service installation](https://github.com/cj-torres/inferenced#install-the-service)

```sh
venv="$HOME/.local/share/inferenced/venv"
socket="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/inferenced-0.4/inference.sock"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/huggingface/hub"
"$venv/bin/python" -m pip install ./packages/inference-client ./packages/hf-infget
"$venv/bin/python" -m pip wheel --no-deps -w "$PWD/wheelhouse" ./packages/inferenced-recipe-text-embedding
"$venv/bin/hf-infget" --socket "$socket" --cache-dir "$cache" install bge-small --wheelhouse "$PWD/wheelhouse"
"$venv/bin/inference" --socket "$socket" inspect bge-small-en-v1.5
```

Give the directory service a tokenizer location that each desktop account can read. These two files come from the same pinned model snapshot that InferenceD downloaded. [BGE-small snapshot](https://huggingface.co/BAAI/bge-small-en-v1.5/tree/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a)

```sh
snapshot="$cache/models--BAAI--bge-small-en-v1.5/snapshots/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
shared=/usr/local/share/ridulian/bge-small-en-v1.5
sudo install -d -m 0755 "$shared"
sudo install -m 0644 "$snapshot/tokenizer.json" "$snapshot/special_tokens_map.json" "$shared/"
```

Edit the existing `[directory]` section of `/etc/ridulian/index.ini`. Change `model` and add `tokenizer` as shown below.

```ini
model = bge-small-en-v1.5
tokenizer = /usr/local/share/ridulian/bge-small-en-v1.5/tokenizer.json
```

On a shared desktop, register the same model with each user’s daemon. Each new search reads the service settings. If you change models after indexing, index the folder again so the saved passages and queries use the same vector space. [Directory service configuration](https://github.com/cj-torres/semantic-engine/blob/main/OPERATIONS.md)

## Search a folder

1. Reopen Files and navigate to a local folder. Expand **Search by meaning…** and select **Index this folder**. Indexing extracts text from formats including Markdown, Word, PDF, EPUB and email.
2. Enter a phrase and select a result to read its matching passage or open the document.
3. Use **Index this folder** again after editing or adding files. Launch `ridulian` from a terminal or application menu to begin in your home folder and switch folders.

The service stores directory indexes under `/var/lib/ridulian` by default. On each query the service checks the requesting user’s directory and file permissions and verifies the live file contents before returning a passage. Removing a user’s access to a file removes that file from their next search. Searching inside a subfolder also finds eligible documents indexed from accessible ancestor folders.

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

The packager uses `dpkg-deb` and writes `dist/ridulian_0.3.0_all.deb`. The window tests use GTK 3, PyGObject, the Nemo 3.0 introspection library and a graphical display. To try the window from the checkout on a configured desktop, run `/usr/bin/python3 search_window.py`. For command-line indexing, use `python3 index_folder.py -- "/path/to/folder"`.

The installed CLI path is `/usr/lib/ridulian-index/semantic-engine`. Set `RIDULIAN_SEMANTIC_ENGINE` to the absolute path of a compatible CLI for development, or `RIDULIAN_INDEX_SOCKET` to an alternate broker socket. If the panel reports an unavailable service, check the socket with `systemctl status ridulian-index.socket`.

## Origins

Ridulian adapts Mesa’s folder-discovery rules from v0.1.3. Its name refers to the ridulian crystal paper used for Leto II’s journals in Frank Herbert’s *God Emperor of Dune*. [Mesa fork and upstream license](UPSTREAM.md)
