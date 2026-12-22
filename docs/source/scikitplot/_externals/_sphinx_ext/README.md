Vendored repository information
===============================

|     |     |     |
| --: | :-- | --- |
| Repository (Remote Git repo URL)         : | https://github.com/scikit-plots/scikit-plots ||
| Version (Ref Branch, Tag, or Commit SHA) : | cf1a68ff125829fe411b87d9b449b7f8085381cd ||
| Commit                                   : | cf1a68ff125829fe411b87d9b449b7f8085381cd ||
| Tree Mode                                : | sha256-tree-v1 ||
| Tree Hash                                : | c1abb3da212c5b6b96154065ae0a8bc1f5bae29e929500eb7d71cc747aac22fa ||
| Retrieved                                : | 2026-12-22T14:32:27Z ||

To update (git clone), run:

~~~bash
bash ./tools/maint_tools/vendor_repo.sh \
  --repo-url https://github.com/scikit-plots/scikit-plots \
  --repo-ref cf1a68ff125829fe411b87d9b449b7f8085381cd \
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
