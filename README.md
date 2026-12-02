# utm-kit

[![CI](https://github.com/saizul/utm-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/saizul/utm-kit/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saizul/utm-kit?sort=semver)](https://github.com/saizul/utm-kit/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/saizul/utm-kit?style=social)](https://github.com/saizul/utm-kit/stargazers)

**Clean, consistent campaign links: build UTM URLs, catch tagging mistakes before they split your reports, and strip trackers from links you share.**

Marketing teams tag links by hand, and small differences (`Facebook` vs `facebook`, `spring sale` vs `spring-sale`) become separate rows in GA4. `utm-kit` builds links with normalised values, checks existing links in CI or a spreadsheet export, and removes UTM and click IDs (`gclid`, `fbclid`, `msclkid` and more) from URLs you paste into posts.

## Features

- `build`: add UTM parameters, lowercased and hyphenated, keeping other query parameters and the fragment
- `check`: errors for missing source/medium/campaign, duplicate or upper-case keys, UTM after `#`; warnings for capitals, spaces, unknown mediums, click IDs and http links
- `strip`: remove UTM parameters and 15 common click IDs, or only one group
- `parse`: print UTM parameters as JSON
- Reads URLs from arguments or stdin (`-`), JSON output, exit codes for CI
- Library API: `build`, `parse`, `strip`, `validate`

## Quick start

```bash
utm-kit build https://example.com/pricing --source newsletter --medium email --campaign "Spring Sale"
# https://example.com/pricing?utm_source=newsletter&utm_medium=email&utm_campaign=spring-sale

utm-kit check "https://example.com/?utm_source=Facebook&utm_campaign=x"
utm-kit strip "https://example.com/post?id=7&fbclid=abc&utm_source=x"
cat links.txt | utm-kit check - --json
```

```python
from utm_kit import build, validate, strip

report = validate(url)
if not report.ok:
    print(report.issues)
```

## Exit codes

`0` ok, `1` errors found (or warnings with `--strict`), `2` bad input.

## FAQ

**Are UTM values case sensitive?** Yes. Analytics tools treat `Email` and `email` as different values, which is why `build` lowercases by default (`--keep-case` turns this off).

**Which mediums count as standard?** The common ones used by default channel groupings (`cpc`, `email`, `social`, `display`, `referral`, `affiliate`, `organic` and similar). Others are allowed but flagged.

## Install

```bash
pip install git+https://github.com/saizul/utm-kit@v0.1.0
```

Python 3.11+, no runtime dependencies. Wheels and an sdist are attached to each [GitHub release](https://github.com/saizul/utm-kit/releases).

## Roadmap and good first issues

- Read URLs from a CSV column (`--column`)
- Add a `--rules` file for allowed sources and mediums per team
- Support Matomo `mtm_` and `pk_` parameters
- Add a `rename` command to bulk-fix values
- Detect URL shorteners and warn
- Add a GitHub Action example
- Add a pre-commit hook for links in Markdown
- Translate messages (Bangla first)

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

## License

MIT, Saizul Amin.
