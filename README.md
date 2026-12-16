# Open Quant & Econ

Yang Xiao's portfolio of eight reproducible applied economics and quantitative research systems.

The portfolio introduces each project through its question, method, finding, and
direct evidence. Sixteen source-linked figures are shared by the website, project
pages, and static Space; each study includes exact values, interpretation, and
its evidence limits. The Space retains metric comparisons, scenario controls,
file search, and shareable project/metric views.

## Live resources

- Website: https://yangxiaoshawn.github.io/
- Website source: https://github.com/YangXiaoShawn/YangXiaoShawn.github.io
- Unified research monorepo: https://github.com/YangXiaoShawn/open-economic-quant
- CasualLab source: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/CasualLab
- Macroeconomics source: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/Macroeconomics
- Mortgage Rate Lock-In repository: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/RealEstate
- Tariff Incidence source: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/TariffIncidence
- Microstructure source: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/Microstructure
- EM Factor Timing source: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/EMFactorTiming
- Polymarket Factors source: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/PolymarketFactors
- Crypto Factors source: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/CryptoFactors
- Full research dataset: https://huggingface.co/datasets/ShawnChamberlain/open-economic-quant-research-data
- Interactive Hugging Face Space: https://huggingface.co/spaces/ShawnChamberlain/open-economic-quant-research-observatory

## Published projects

| Project | Research area | Status | Reproduce |
| --- | --- | --- | --- |
| CasualLab | Causal inference, experimental economics, market design | Public live | `make reproduce` |
| Macroeconomics | Real-time macro forecasting and vintage analysis | Public live | `python -m macro_nowcast.pipeline` |
| Mortgage Rate Lock-In | Housing economics, mortgage finance, applied econometrics | Public live | `make reproduce-sample` |
| Tariff Incidence | International trade, tariff pass-through, supply-chain propagation | Public live | `make reproduce-sample` |
| Order Flow to Price Impact | Market microstructure, exploratory execution simulation | Public live · reference only | `make reproduce-sample` |
| Emerging-Market Factor Timing | Empirical asset pricing, emerging markets, macro conditioning | Public live | `make reproduce-sample` |
| Prediction-Market Factor Anatomy | Prediction markets, contract calibration, cross-sectional signals | Public live | `make reproduce-sample` |
| Crypto Perpetual Factor Transfer | Digital assets, perpetual futures, factor transfer and post-publication tracking | Public live | `make reproduce-sample` |

GitHub hosts the unified `open-economic-quant` monorepo and standalone project mirrors, while Hugging Face provides the full research data and interactive evidence. Findings and publication boundaries remain explicit, including a checksum-verified Microstructure scenario summary.

## Repository architecture

- GitHub Pages is deployed only by `.github/workflows/deploy-pages.yml` on every push to `main`. The workflow publishes the staged site, not the branch.
- `index.html` and the section directories are the website. `scripts/`, `manifests/`, `apps/`, `build/`, `docs/`, `content/`, and repository Markdown stay in git and are left out of the Pages artifact.
- `projects/` contains permanent project pages and each project's site `project.yaml`.
- Project code lives in the unified `open-economic-quant` monorepo and standalone repositories; `scripts/project_sources.py` reads local monorepo checkouts or fetches build inputs at pinned commits.
- `apps/space/` contains the Hugging Face Space source.
- `manifests/` records inventory, publication rights, dataset state, and deployed resources.
- `scripts/` generates the catalog, validates releases, packages data, and verifies deployment.
- `docs/` records architecture, governance, reproducibility, security, and deployment policy.

## Quick start

```bash
python3 scripts/build_space_catalog.py
python3 scripts/build_research_portfolio.py
python3 scripts/build_site_data.py
python3 scripts/validate_projects.py
python3 scripts/verify_deployment.py
```

Use `make verify-online` to include public URL checks. Dataset and Space publishing require an authenticated Hugging Face session; credentials are never stored in this repository.

## Adding a project

Create `projects/<slug>/` with a complete `project.yaml`, then run `python3 scripts/build_site_data.py`. The public catalog JSON, section pages, sitemap, and feed are regenerated from project metadata.

Research narration and figure generation live in `scripts/build_research_portfolio.py`.
`assets/data/research_details.json` holds compact, published aggregate extracts
with their source paths; `assets/data/evidence.json` supplies the existing metric
catalog. Run `make build` after editing the shared narration, CSS, or evidence.
Generated regions preserve the technical notes and interactive explorer. Do not
edit the generated SVGs or the Space copy of `portfolio.css` directly.

## Data and publication policy

Code, small fixtures, schemas, and documentation belong on GitHub. Full publishable research data belongs in the Hugging Face Dataset. Raw assets with unknown redistribution rights remain marked `RIGHTS_UNKNOWN`; adding a new source requires a publication-rights review.

## Citation and contribution

See `CITATION.cff`, `CONTRIBUTING.md`, and `docs/REPRODUCIBILITY.md`. Security reports should follow `SECURITY.md` and must never include credentials in a public issue.
