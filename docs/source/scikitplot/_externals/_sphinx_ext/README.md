Vendored repository information
===============================

|     |     |     |
| --: | :-- | --- |
| Repository (Remote Git repo URL)         : | https://github.com/scikit-plots/scikit-plots ||
| Version (Ref Branch, Tag, or Commit SHA) : | 1f2297407f569daea45bb0cc3dcd16d6740c224d ||
| Commit                                   : | 1f2297407f569daea45bb0cc3dcd16d6740c224d ||
| Tree Mode                                : | sha256-tree-v1 ||
| Tree Hash                                : | b932342f2658fb50216531d4bd7bce71448fea546d79c36589b19764805f566c ||
| Retrieved                                : | 2026-12-22T13:57:55Z ||

To update (git clone), run:

~~~bash
bash ./tools/maint_tools/vendor_repo.sh \
  --repo-url https://github.com/scikit-plots/scikit-plots \
  --repo-ref 1f2297407f569daea45bb0cc3dcd16d6740c224d \
  --target-dir /home/runner/work/_temp/vend \
  --move-to ./docs/source/scikitplot/_externals/_sphinx_ext \
  --nested-folder scikitplot/_externals/_sphinx_ext \
  --src-subdirs scikitplot/_externals/_sphinx_ext \
  --readme-name README.md --lf-line-endings
~~~

To update only the tree hash (no git clone):

~~~bash
bash ./tools/maint_tools/vendor_repo.sh \
  --target-dir ./docs/source/scikitplot/_externals/_sphinx_ext \
  --update-hash
~~~

To add missing __init__.py files and/or future-annotations imports without re-cloning:

~~~bash
bash ./tools/maint_tools/vendor_repo.sh \
  --target-dir ./docs/source/scikitplot/_externals/_sphinx_ext \
  --ensure-init-py \
  --future-annotations
~~~

To verify in CI:

~~~bash
bash ./tools/maint_tools/vendor_repo.sh --target-dir ./docs/source/scikitplot/_externals/_sphinx_ext --check
~~~

~~~bash
# python ./tools/maint_tools/verify_vendor.py ./scikitplot/
python ./tools/maint_tools/verify_vendor.py "./docs/source/scikitplot/_externals/_sphinx_ext"  # --json --pretty
~~~
