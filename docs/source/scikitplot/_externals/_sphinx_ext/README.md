Vendored repository information
===============================

|     |     |     |
| --: | :-- | --- |
| Repository (Remote Git repo URL)         : | https://github.com/scikit-plots/scikit-plots ||
| Version (Ref Branch, Tag, or Commit SHA) : | 2472da820768bc718604ad151c0fb13b28bcb55b ||
| Commit                                   : | 2472da820768bc718604ad151c0fb13b28bcb55b ||
| Tree Mode                                : | sha256-tree-v1 ||
| Tree Hash                                : | 4ecb1c2b8c461b48b551fa2504f2b2ce0b737e1fd779a0cfaf568839fa04a41b ||
| Retrieved                                : | 2026-12-22T08:17:17Z ||

To update (git clone), run:

~~~bash
bash ./tools/maint_tools/vendor_repo.sh \
  --repo-url https://github.com/scikit-plots/scikit-plots \
  --repo-ref 2472da820768bc718604ad151c0fb13b28bcb55b \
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
