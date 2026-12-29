# Changelog

## [0.2.1](https://github.com/d0ugal/aspen-discovery-homeassistant/compare/v0.2.0...v0.2.1) (2026-12-29)


### Documentation

* explain that the development library is blocking access ([8cf7196](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/8cf719644b05a6d4e8d9c16cf406e0a7b7dae507))

## [0.2.0](https://github.com/d0ugal/aspen-discovery-homeassistant/compare/v0.1.0...v0.2.0) (2026-12-29)


### Features

* add a next due date sensor, and make names translatable ([e5c6318](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/e5c63188d3d4f7193b5f9d02b605a189d4974a49))
* let users name each account, and change it later ([1df0d30](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/1df0d30b53a8f8a848023febbc0afc78d94b55cb))


### Bug Fixes

* **deps:** update dependency habluetooth to v10 ([#51](https://github.com/d0ugal/aspen-discovery-homeassistant/issues/51)) ([07bcb29](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/07bcb2929d393fd4553a48f1e899582d4e36fa84))


### Documentation

* rewrite the README and track the integration quality scale ([f5af6be](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/f5af6be74ba2ef3d6a07dc1e8fae9ba725542dee))

## [0.1.0](https://github.com/d0ugal/aspen-discovery-homeassistant/compare/v0.0.5...v0.1.0) (2026-12-29)


### Features

* add diagnostics without personal details ([cd64cc9](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/cd64cc9b071b43e861e6f51a6973ca72e3ad50e9)), refs [#38](https://github.com/d0ugal/aspen-discovery-homeassistant/issues/38)
* ask for a new PIN when the library rejects the saved one ([c6aa609](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/c6aa609f04b279adae3d0714bfaee67e26837b70))
* report the result of renewing, and allow renewing one account ([6932095](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/6932095da2dac8388285d3b61676693ca471bef1)), refs [#34](https://github.com/d0ugal/aspen-discovery-homeassistant/issues/34)


### Bug Fixes

* explain when a library blocks Home Assistant, and stop retrying every few minutes ([ad10b71](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/ad10b7182e5a1303f4147103389db37777f00919))
* show field labels and error messages in the setup form ([39a8e25](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/39a8e2517e60dd289c643a9d99660f9c9c457a79))
* show the right due date in time zones behind UTC ([335953a](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/335953a68349f27565ecfb74fd1ccfe189e7338d)), refs [#33](https://github.com/d0ugal/aspen-discovery-homeassistant/issues/33)

## [0.0.5](https://github.com/d0ugal/aspen-discovery-homeassistant/compare/v0.0.4...v0.0.5) (2026-05-04)


### Bug Fixes

* only track div depth in checkout HTML parser to avoid void element drift ([04a5d28](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/04a5d28e2c3caccbceff51c11189d65edac994e6))

## [0.0.4](https://github.com/d0ugal/aspen-discovery-homeassistant/compare/v0.0.3...v0.0.4) (2026-05-04)


### Bug Fixes

* fall back to AJAX HTML parsing when UserAPI is blocked by IP ([7449c34](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/7449c3457e56d4e2d343141a90cf621a4d874d37))

## [0.0.3](https://github.com/d0ugal/aspen-discovery-homeassistant/compare/v0.0.2...v0.0.3) (2026-05-04)


### Bug Fixes

* clamp overdue items to today in calendar view ([582b8d2](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/582b8d24694f634103d5429de057fd4e7018aa82))
* reduce poll interval to 3 hours ([69aea4c](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/69aea4cd2f3c6ff73318cc39909e45d88ad809c4))

## [0.0.2](https://github.com/d0ugal/aspen-discovery-homeassistant/compare/v0.0.1...v0.0.2) (2026-05-04)


### Bug Fixes

* resolve CI failures and add release-please + renovate ([cfd94cd](https://github.com/d0ugal/aspen-discovery-homeassistant/commit/cfd94cd08f4a449569a5fcd9006f2f2219e81654))
