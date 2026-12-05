# Mesa fork and attribution

Ridulian Search forks [Mesa](https://github.com/biantsh/mesa) at [v0.1.3, commit b8fc4f70051cf3bc53c7c2b177e65222055252c8](https://github.com/biantsh/mesa/tree/b8fc4f70051cf3bc53c7c2b177e65222055252c8). The Ridulian branch preserves the upstream commit history through that release.

The folder exclusions in `index_folder.py` are a Python adaptation of Mesa’s `is_others_folder`. They preserve the unconditional dependency-folder names, cache markers, build-folder checks against parent manifests, and special cases for Go, Ruby, PHP and R dependency trees. The upstream copyright and MIT license accompany the source and binary distribution. [Original source](https://github.com/biantsh/mesa/blob/b8fc4f70051cf3bc53c7c2b177e65222055252c8/app/src-tauri/src/code_scope.rs#L31-L95) · [Upstream license](LICENSE.Mesa)

Nemo opens the search panel in the selected folder. Ridulian scans that tree on request. The Ridulian Index service, built from Semantic Engine, extracts documents, stores passages in directory-specific Qdrant collections, and checks the requesting user's file access. InferenceD runs the embedding model. [Component roles](README.md#related-projects)
