Vendored repository information
===============================

|     |     |     |
| --: | :-- | --- |
| Repository (Remote Git repo URL)         : | https://github.com/scikit-plots/scikit-plots ||
| Version (Ref Branch, Tag, or Commit SHA) : | 022273e9d4e404191e4c84455f8395a76b94cf7e ||
| Commit                                   : | 022273e9d4e404191e4c84455f8395a76b94cf7e ||
| Tree Mode                                : | sha256-tree-v1 ||
| Tree Hash                                : | 39bc26a8ce7abf9a4d5e838fd333ec4906cdd356b32483ed085c1edd102ad15f ||
| Retrieved                                : | 2026-12-24T00:02:43Z ||

To update (git clone), run:

~~~bash
bash ./tools/maint_tools/vendor_repo.sh \
  --repo-url https://github.com/scikit-plots/scikit-plots \
  --repo-ref 022273e9d4e404191e4c84455f8395a76b94cf7e \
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
