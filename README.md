# Scikit-plots Learn

🌕 Learning Hub • AI-Powered ✨ — Literally an AI-powered, not AI-based,
learning center.

📚 🖶 An AI-powered (modern printing press) learning hub providing structured
discussions and curated learning resources for scikit-plots community.

The Learning Hub are publicly available online on [Read The Docs](https://scikit-plots-learn.readthedocs.io).

## Maintaining

The site's Sphinx extensions under `docs/source/scikitplot/_externals/_sphinx_ext` are a copy of
[scikit-plots](https://github.com/scikit-plots/scikit-plots). Never edit them here: fix upstream,
then refresh the copy.

| Task | How |
|---|---|
| Refresh the copy | **Actions > vendor-update > Run workflow** (`ref`: a scikit-plots branch, tag or commit; default `main`). It re-vendors, checks the tree hash and opens a pull request; it proposes nothing when the extensions did not change. |
| Check the copy | **vendor-check** runs on every pull request and push that touches it. |
| See where learn, the template and the AI Space stand | In scikit-plots: **Actions > CD 📚 Docs stack** (`status`; also daily), or `python tools/maint_tools/docs_stack_status.py` from a scikit-plots checkout. |
| Update learn, the template and the Space together | In scikit-plots: **CD 📚 Docs stack** → `propose`, merge the pull requests, then `deploy`. |
| Publish a reviewed AI Learn page | **AI ✨ Learn reviewed publication**, started by the AI proxy. |

Setup: Settings > Actions > General > "Allow GitHub Actions to create and approve pull requests".

### Troubleshooting

| Symptom | Fix |
|---|---|
| **vendor-check** fails on the tree hash | A vendored file was edited here. Run **vendor-update** with the commit `vendor.lock.json` names (or a newer one). |
| **vendor-update**: "GitHub Actions is not permitted to create or approve pull requests" | Enable the setting above. |
| **vendor-update**: "ref must be a branch, tag or commit name" | Give a scikit-plots branch, tag or commit id. |
| The **vendor-update** pull request shows no checks | A pull request opened with `GITHUB_TOKEN` starts no other workflow (a GitHub rule); the run already checked the tree hash. Close and reopen it to run **vendor-check** too. |

More: [the docs stack guide](https://github.com/scikit-plots/scikit-plots/blob/main/maintenances/_externals/_sphinx_ext/_sphinx_ai_assistant/_hf_spaces_proxy/README.md#the-docs-stack-update-deploy-track)
in scikit-plots.

## See Also:

- https://github.com/scikit-plots/learn
- https://github.com/scikit-plots/scikit-plots