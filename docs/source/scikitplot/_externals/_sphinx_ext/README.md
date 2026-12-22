Vendored repository information
===============================

|     |     |     |
| --: | :-- | --- |
| Repository (Remote Git repo URL)         : | https://github.com/scikit-plots/scikit-plots ||
| Version (Ref Branch, Tag, or Commit SHA) : | 9ea07a75e32e7324f5f266315e20090f937a164a ||
| Commit                                   : | 9ea07a75e32e7324f5f266315e20090f937a164a ||
| Tree Mode                                : | sha256-tree-v1 ||
| Tree Hash                                : | e7935b6e7f608923e89e6fa7e4a7616c79385c3d111fb37801410a5cfd9ae93d ||
| Retrieved                                : | 2026-12-22T01:53:30Z ||

To update (git clone), run:

~~~bash
bash ./tools/maint_tools/vendor_repo.sh \
  --repo-url https://github.com/scikit-plots/scikit-plots \
  --repo-ref 9ea07a75e32e7324f5f266315e20090f937a164a \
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
