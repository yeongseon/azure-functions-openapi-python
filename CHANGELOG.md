# Changelog

All notable changes to this project will be documented in this file.
## [0.33.0](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.32.2...v0.33.0) (2026-12-24)


### Features

* **cli:** add tool version flag, --api-version, module invocation and argv injection ([#1080](https://github.com/yeongseon/azure-functions-openapi-python/issues/1080)) ([eec5c88](https://github.com/yeongseon/azure-functions-openapi-python/commit/eec5c88bcb900be6d46d66a069594aaf6715e14b)), refs [#956](https://github.com/yeongseon/azure-functions-openapi-python/issues/956)


### Bug Fixes

* **cli:** correct output streams and cross-platform atomic writes ([#1076](https://github.com/yeongseon/azure-functions-openapi-python/issues/1076)) ([535b80e](https://github.com/yeongseon/azure-functions-openapi-python/commit/535b80ee693e0914086ae35a017fe2e17284811e))
* **cli:** report the console script name for module invocation ([#1084](https://github.com/yeongseon/azure-functions-openapi-python/issues/1084)) ([c42ec8c](https://github.com/yeongseon/azure-functions-openapi-python/commit/c42ec8c42592735430efe9d97d993db2b9723ab6)), refs [#1083](https://github.com/yeongseon/azure-functions-openapi-python/issues/1083)
* **spec:** correct generated documents and diagnostics ([#1077](https://github.com/yeongseon/azure-functions-openapi-python/issues/1077)) ([b7737a4](https://github.com/yeongseon/azure-functions-openapi-python/commit/b7737a4c926bf7b148aef018446917c4659373e3))
* **spec:** emit a structured warning for path constraint conflicts ([b7737a4](https://github.com/yeongseon/azure-functions-openapi-python/commit/b7737a4c926bf7b148aef018446917c4659373e3))
* **spec:** omit no-content response models and pre-3.2 itemSchema ([b7737a4](https://github.com/yeongseon/azure-functions-openapi-python/commit/b7737a4c926bf7b148aef018446917c4659373e3))
* **spec:** reject conflicting inferred security scheme definitions ([b7737a4](https://github.com/yeongseon/azure-functions-openapi-python/commit/b7737a4c926bf7b148aef018446917c4659373e3))
* **spec:** remove paths left without operations ([b7737a4](https://github.com/yeongseon/azure-functions-openapi-python/commit/b7737a4c926bf7b148aef018446917c4659373e3))
* **spec:** report raw request bodies dropped on bodyless methods ([b7737a4](https://github.com/yeongseon/azure-functions-openapi-python/commit/b7737a4c926bf7b148aef018446917c4659373e3))
* **swagger:** correct meta CSP and OAuth header checks ([#1078](https://github.com/yeongseon/azure-functions-openapi-python/issues/1078)) ([49fd1c8](https://github.com/yeongseon/azure-functions-openapi-python/commit/49fd1c844e22997a5f35150e5884ddbf93d38de3))

## [0.32.2](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.32.1...v0.32.2) (2026-12-17)


### Bug Fixes

* **notification-request:** match the 400 response Validation now documents ([#1045](https://github.com/yeongseon/azure-functions-openapi-python/issues/1045)) ([6092f77](https://github.com/yeongseon/azure-functions-openapi-python/commit/6092f77eb5ca0286c175853f07f4af2022bab029))

## [0.32.1](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.32.0...v0.32.1) (2026-12-01)


### Bug Fixes

* **routes:** serve OpenAPI YAML using the registered application/yaml media type ([#1013](https://github.com/yeongseon/azure-functions-openapi-python/issues/1013)) ([f1b49ee](https://github.com/yeongseon/azure-functions-openapi-python/commit/f1b49eee67f36bb2b1021b0b108211aa9799fa3e))

## [0.32.0](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.31.0...v0.32.0) (2026-11-30)


### Features

* **cli:** configure specification generation with project settings ([#1000](https://github.com/yeongseon/azure-functions-openapi-python/issues/1000)) ([124957b](https://github.com/yeongseon/azure-functions-openapi-python/commit/124957b64096357348a9d593e52ebbb3ab87aa44))
* **routes:** resolve the host route prefix during documentation registration ([#990](https://github.com/yeongseon/azure-functions-openapi-python/issues/990)) ([2090460](https://github.com/yeongseon/azure-functions-openapi-python/commit/20904602a7ac59fe0331ea8506acdbfcc1060020))
* **swagger:** allow caller-hosted documentation assets without jsDelivr ([#995](https://github.com/yeongseon/azure-functions-openapi-python/issues/995)) ([1ad7d03](https://github.com/yeongseon/azure-functions-openapi-python/commit/1ad7d034a24522708f25d12a92a0960b9e1f405c))
* **swagger:** support Entra authorization-code sign-in with PKCE ([#996](https://github.com/yeongseon/azure-functions-openapi-python/issues/996)) ([f945e9b](https://github.com/yeongseon/azure-functions-openapi-python/commit/f945e9b18ccbc8062b70431044f508e357ba7a59))


### Bug Fixes

* **ci:** restore Playwright browser lane after Ubuntu 26.04 runner change ([#989](https://github.com/yeongseon/azure-functions-openapi-python/issues/989)) ([987b900](https://github.com/yeongseon/azure-functions-openapi-python/commit/987b900dc7f2b9434f92cf65eb5f85a53b550b9b))
* **errors:** allow exception notes on unsupported Azure route templates ([#987](https://github.com/yeongseon/azure-functions-openapi-python/issues/987)) ([5f10d69](https://github.com/yeongseon/azure-functions-openapi-python/commit/5f10d6983e34a0cc56e42d9c7c49f0c522d0df8a))
* **migration:** direct legacy generation imports to the app-aware public API ([#988](https://github.com/yeongseon/azure-functions-openapi-python/issues/988)) ([07e29f9](https://github.com/yeongseon/azure-functions-openapi-python/commit/07e29f9c45a04a538f1423aab57abba12137fef2))
* **schema:** raise the Pydantic floor to 2.11.0 and pin it in CI ([#986](https://github.com/yeongseon/azure-functions-openapi-python/issues/986)) ([97d1a7e](https://github.com/yeongseon/azure-functions-openapi-python/commit/97d1a7ef1ed14606b24dd06ccf0dab26ee90686f))
* **swagger:** make transport and request header policy configurable ([#992](https://github.com/yeongseon/azure-functions-openapi-python/issues/992)) ([469cc64](https://github.com/yeongseon/azure-functions-openapi-python/commit/469cc64faee06155021534b93252da0e4d281c40))


### Performance

* **routes:** cache rendered specifications per registration and support conditional GET ([#993](https://github.com/yeongseon/azure-functions-openapi-python/issues/993)) ([208538e](https://github.com/yeongseon/azure-functions-openapi-python/commit/208538e5c6a5ac9a30ad95c42da3550282487072))

## [0.31.0](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.30.1...v0.31.0) (2026-11-01)


### Features

* **docs-routes:** forward protected Swagger UI keys by header instead of embedding them ([#823](https://github.com/yeongseon/azure-functions-openapi-python/issues/823)) ([0ca1550](https://github.com/yeongseon/azure-functions-openapi-python/commit/0ca155012502c9775f00b8133566c0b24b310418))
* **endpoint:** consume versioned response media-type and header metadata ([#874](https://github.com/yeongseon/azure-functions-openapi-python/issues/874)) ([b2fbd20](https://github.com/yeongseon/azure-functions-openapi-python/commit/b2fbd20fd567a589bd151a552f4b3c9db1aca60e))
* **routes:** add opt-in route prefix resolution from host.json ([#869](https://github.com/yeongseon/azure-functions-openapi-python/issues/869)) ([28a17ab](https://github.com/yeongseon/azure-functions-openapi-python/commit/28a17ab86959b8a781bce4887fb04444f833b9d1))


### Bug Fixes

* **bridge:** detect conflicts between model shorthand and endpoint schemas ([#792](https://github.com/yeongseon/azure-functions-openapi-python/issues/792)) ([9c5bec9](https://github.com/yeongseon/azure-functions-openapi-python/commit/9c5bec986c5366b522cbe25d3fb2e271240a5875))
* **bridge:** preserve method expansion provenance during app scans ([#793](https://github.com/yeongseon/azure-functions-openapi-python/issues/793)) ([7a84e4f](https://github.com/yeongseon/azure-functions-openapi-python/commit/7a84e4f2378e7cb2816ad3bd4d01e744f9b96ab9))
* **cli:** fail --route-prefix auto when host.json cannot be used ([#879](https://github.com/yeongseon/azure-functions-openapi-python/issues/879)) ([4f8cd36](https://github.com/yeongseon/azure-functions-openapi-python/commit/4f8cd3643521d8615a8a7c1a70ce3cd984974bcc))
* **cli:** name the --app target and exception type when the import fails ([#864](https://github.com/yeongseon/azure-functions-openapi-python/issues/864)) ([211f4ae](https://github.com/yeongseon/azure-functions-openapi-python/commit/211f4ae51447c808fc5a45c68cdadbfe9478e019))
* **docs-routes:** declare the trigger parameter so registered routes load on a Functions host ([#815](https://github.com/yeongseon/azure-functions-openapi-python/issues/815)) ([5f4945b](https://github.com/yeongseon/azure-functions-openapi-python/commit/5f4945bbed49eae51152030fbdfc4a40ad4937b1))
* **routes:** apply host prefixes to discovered binding routes ([#797](https://github.com/yeongseon/azure-functions-openapi-python/issues/797)) ([12e1f38](https://github.com/yeongseon/azure-functions-openapi-python/commit/12e1f382efe2d7f66ea94dc87cc74ea7010c72c0))
* **schema:** generate response schemas in serialization mode ([#796](https://github.com/yeongseon/azure-functions-openapi-python/issues/796)) ([193dd5a](https://github.com/yeongseon/azure-functions-openapi-python/commit/193dd5a758badc70005b8fc0cc73faf7c14edaa1))
* **schema:** preserve component graphs when generic and raw schemas collide ([#791](https://github.com/yeongseon/azure-functions-openapi-python/issues/791)) ([c031efe](https://github.com/yeongseon/azure-functions-openapi-python/commit/c031efeba83d1027c7dc52210107ed40071662f4))
* **spec:** convert non-null type arrays and audit inline schemas for OpenAPI 3.0 ([#863](https://github.com/yeongseon/azure-functions-openapi-python/issues/863)) ([cf1bff8](https://github.com/yeongseon/azure-functions-openapi-python/commit/cf1bff8ebbbfd703c29f2382628075e9952e711e))
* **spec:** distinguish booleans from numbers when merging schema constraints ([#885](https://github.com/yeongseon/azure-functions-openapi-python/issues/885)) ([a74cfb8](https://github.com/yeongseon/azure-functions-openapi-python/commit/a74cfb8203c0b988bceb40f2331782abcc50436d))
* **spec:** drop and report JSON Schema keywords that OpenAPI 3.0 does not define ([#876](https://github.com/yeongseon/azure-functions-openapi-python/issues/876)) ([2ba6c06](https://github.com/yeongseon/azure-functions-openapi-python/commit/2ba6c06127bfc15f33e748ab99c17e05257a212b))
* **spec:** keep nullable references exact when converting to OpenAPI 3.0 ([#880](https://github.com/yeongseon/azure-functions-openapi-python/issues/880)) ([97b2d9f](https://github.com/yeongseon/azure-functions-openapi-python/commit/97b2d9f24b3edf3e0e7e829d509f9a4b8dbf551b))
* **spec:** keep the stricter constraint when 3.0 conversion folds overlapping keywords ([#873](https://github.com/yeongseon/azure-functions-openapi-python/issues/873)) ([c31009b](https://github.com/yeongseon/azure-functions-openapi-python/commit/c31009bb75282a13a624d71fc5092fe37565266c))
* **spec:** reject or report lossy OpenAPI 3.0 schema conversion ([#795](https://github.com/yeongseon/azure-functions-openapi-python/issues/795)) ([14d6dd6](https://github.com/yeongseon/azure-functions-openapi-python/commit/14d6dd6a5c266f1e5c06e5015a256fa0ce8edfdb))
* **spec:** report an open prefixItems tail and keep array items valid in OpenAPI 3.0 output ([#881](https://github.com/yeongseon/azure-functions-openapi-python/issues/881)) ([3dd3b84](https://github.com/yeongseon/azure-functions-openapi-python/commit/3dd3b8451f13e896ca6686e550de455db566fcaa))
* **spec:** scope generated operations to the selected FunctionApp ([#849](https://github.com/yeongseon/azure-functions-openapi-python/issues/849)) ([a532f4a](https://github.com/yeongseon/azure-functions-openapi-python/commit/a532f4a8a285bfb031debbda9c0b000ed5a12b6e))
* **spec:** validate operations nested under additionalOperations ([#798](https://github.com/yeongseon/azure-functions-openapi-python/issues/798)) ([70863d1](https://github.com/yeongseon/azure-functions-openapi-python/commit/70863d1f9baa9c36e53f78a60f19dd3c917700e5)), closes [#785](https://github.com/yeongseon/azure-functions-openapi-python/issues/785)
* **swagger-ui:** redact query string from client-side console.log ([#807](https://github.com/yeongseon/azure-functions-openapi-python/issues/807)) ([9fce511](https://github.com/yeongseon/azure-functions-openapi-python/commit/9fce5119a67c72b58c566ee9bc248fcbdf69e1ed)), closes [#806](https://github.com/yeongseon/azure-functions-openapi-python/issues/806)
* **swagger:** prevent function keys from being written to logs ([#790](https://github.com/yeongseon/azure-functions-openapi-python/issues/790)) ([49a3a2b](https://github.com/yeongseon/azure-functions-openapi-python/commit/49a3a2b402cc1a5100800fc961d680023d39db22))

## [0.30.1](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.30.0...v0.30.1) (2026-10-14)


### Bug Fixes

* **bridge:** accept equivalent duplicate response models ([#772](https://github.com/yeongseon/azure-functions-openapi-python/issues/772)) ([989dc60](https://github.com/yeongseon/azure-functions-openapi-python/commit/989dc60c12e33c5703fb339a3f14ad67f9dd6113))

## [0.30.0](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.29.1...v0.30.0) (2026-10-11)


### Features

* **cli:** expose auth-level inference ([#763](https://github.com/yeongseon/azure-functions-openapi-python/issues/763)) ([833897c](https://github.com/yeongseon/azure-functions-openapi-python/commit/833897c05cf68953f526cdb825a82ef738716814))
* **routes:** add a documentation-route registration helper ([#768](https://github.com/yeongseon/azure-functions-openapi-python/issues/768)) ([6066008](https://github.com/yeongseon/azure-functions-openapi-python/commit/60660086d7b97a7c8096aa6334e09a58c2982003))


### Bug Fixes

* **cli:** write generated specifications atomically ([#762](https://github.com/yeongseon/azure-functions-openapi-python/issues/762)) ([a63ca50](https://github.com/yeongseon/azure-functions-openapi-python/commit/a63ca5091a73f3c78aad8b714a75f593f2b50a33))
* **routes:** reject unsupported Azure route semantics ([#760](https://github.com/yeongseon/azure-functions-openapi-python/issues/760)) ([cd27c8e](https://github.com/yeongseon/azure-functions-openapi-python/commit/cd27c8e4350518fd6cd2f4b456a2a149eef9e5c9))
* **spec:** include operation context in schema failures ([#761](https://github.com/yeongseon/azure-functions-openapi-python/issues/761)) ([64995d8](https://github.com/yeongseon/azure-functions-openapi-python/commit/64995d88c2a24bbf768df6c607f1399430c7b912))


### Performance

* **spec:** establish generation regression budgets ([#769](https://github.com/yeongseon/azure-functions-openapi-python/issues/769)) ([a9c0d4c](https://github.com/yeongseon/azure-functions-openapi-python/commit/a9c0d4c5f30c778d4c6e6f2c6b72693fe8c44a19))

## [0.29.1](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.29.0...v0.29.1) (2026-10-07)


### Bug Fixes

* **spec:** resolve routes for either decorator order ([#736](https://github.com/yeongseon/azure-functions-openapi-python/issues/736)) ([c7cd677](https://github.com/yeongseon/azure-functions-openapi-python/commit/c7cd67768b533049a011a65107df32d7de0b6080)), closes [#735](https://github.com/yeongseon/azure-functions-openapi-python/issues/735)

## [0.29.0](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.28.0...v0.29.0) (2026-10-06)


### Features

* **python:** require Python 3.11 or newer ([8c592db](https://github.com/yeongseon/azure-functions-openapi-python/commit/8c592dbbc77e74a2cffc2867d37f18d7c2658e24))

## [0.28.0](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.27.1...v0.28.0) (2026-10-04)


### Features

* **spec:** accept top-level metadata in get_openapi_json and get_openapi_yaml ([#723](https://github.com/yeongseon/azure-functions-openapi-python/issues/723)) ([5babfb5](https://github.com/yeongseon/azure-functions-openapi-python/commit/5babfb5c4cd1fff926eecbfd388b817575120a4f))


### Bug Fixes

* **cli:** import app modules from the invocation directory ([#721](https://github.com/yeongseon/azure-functions-openapi-python/issues/721)) ([2f8799c](https://github.com/yeongseon/azure-functions-openapi-python/commit/2f8799c3489a06085ded7f8f0da4a6e1c0eec393))
* **decorator:** do not freeze SDK routes before function_name is applied ([#717](https://github.com/yeongseon/azure-functions-openapi-python/issues/717)) ([4d058ad](https://github.com/yeongseon/azure-functions-openapi-python/commit/4d058ad8f97d62055e1dcb80926894dd9fdb6339))
* **routes:** accept the full Azure route template syntax ([#719](https://github.com/yeongseon/azure-functions-openapi-python/issues/719)) ([ef7d995](https://github.com/yeongseon/azure-functions-openapi-python/commit/ef7d9958da63c4309531e6dd9301a04d846f91da))
* **routes:** synthesize parameters for unconstrained route variables ([#718](https://github.com/yeongseon/azure-functions-openapi-python/issues/718)) ([48db642](https://github.com/yeongseon/azure-functions-openapi-python/commit/48db6425351a48464d688e76c6de182eed48b781))
* **schema:** preserve parent identity across nested model collisions ([#715](https://github.com/yeongseon/azure-functions-openapi-python/issues/715)) ([275aa4d](https://github.com/yeongseon/azure-functions-openapi-python/commit/275aa4df939836a997ec9e1971fe4b2628627623))
* **schema:** rewrite discriminator mapping refs when hoisting ([#720](https://github.com/yeongseon/azure-functions-openapi-python/issues/720)) ([77e8de3](https://github.com/yeongseon/azure-functions-openapi-python/commit/77e8de37c3286432b8b8778f727b03abd3189863))
* **swagger:** handle absolute URLs and nonce-bearing custom CSP ([#722](https://github.com/yeongseon/azure-functions-openapi-python/issues/722)) ([4bd8f22](https://github.com/yeongseon/azure-functions-openapi-python/commit/4bd8f22f82616c6fa6c4cdf7e18c69778a71135e))

## [0.27.1](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.27.0...v0.27.1) (2026-10-02)


### Bug Fixes

* **spec:** down-convert examples and patternProperties for OpenAPI 3.0 ([#697](https://github.com/yeongseon/azure-functions-openapi-python/issues/697)) ([0fb730f](https://github.com/yeongseon/azure-functions-openapi-python/commit/0fb730f865eabf5d27e1c981e8d099d14377d0df))
* **spec:** down-convert exclusive bounds for OpenAPI 3.0 ([#693](https://github.com/yeongseon/azure-functions-openapi-python/issues/693)) ([1724710](https://github.com/yeongseon/azure-functions-openapi-python/commit/172471021a38d01e8a7bcf79a19064027c9db67e))

## [0.27.0](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.26.0...v0.27.0) (2026-10-01)


### Bug Fixes

* **compat:** deprecate Python 3.10 ahead of its removal ([#676](https://github.com/yeongseon/azure-functions-openapi-python/issues/676)) ([c8365c8](https://github.com/yeongseon/azure-functions-openapi-python/commit/c8365c891a8af983983fce23d8ab112571feaf0d))
* **infra:** default the Bicep runtime to a supported Python ([#669](https://github.com/yeongseon/azure-functions-openapi-python/issues/669)) ([323334b](https://github.com/yeongseon/azure-functions-openapi-python/commit/323334be2c57cb99af1632cfd170aee250b58444))
* **metadata:** validate the top-level license object in strict mode ([#683](https://github.com/yeongseon/azure-functions-openapi-python/issues/683)) ([9667b80](https://github.com/yeongseon/azure-functions-openapi-python/commit/9667b8098255e016a399d4ec22aa93eb69b6abe5))
* **parameters:** reject parameters without schema or content ([#682](https://github.com/yeongseon/azure-functions-openapi-python/issues/682)) ([93690f1](https://github.com/yeongseon/azure-functions-openapi-python/commit/93690f1b361a9730941858ad2172b35ec2afee6a))
* **routes:** normalize required Azure inline constraints in OpenAPI paths ([#674](https://github.com/yeongseon/azure-functions-openapi-python/issues/674)) ([f534767](https://github.com/yeongseon/azure-functions-openapi-python/commit/f534767f4bb5760aeea14bd88c3c5ebe2cef1522)), closes [#612](https://github.com/yeongseon/azure-functions-openapi-python/issues/612)
* **spec:** detach generated metadata and sibling operations ([#672](https://github.com/yeongseon/azure-functions-openapi-python/issues/672)) ([7ec4f6c](https://github.com/yeongseon/azure-functions-openapi-python/commit/7ec4f6c252859af72a929f676cdd1def85373932)), closes [#611](https://github.com/yeongseon/azure-functions-openapi-python/issues/611)
* **spec:** down-convert const for OpenAPI 3.0 ([#677](https://github.com/yeongseon/azure-functions-openapi-python/issues/677)) ([f1087f4](https://github.com/yeongseon/azure-functions-openapi-python/commit/f1087f4deca6c0f2dcd4a78110c03345d27ca456))
* **spec:** down-convert fixed-length tuples for OpenAPI 3.0 ([#680](https://github.com/yeongseon/azure-functions-openapi-python/issues/680)) ([4d67912](https://github.com/yeongseon/azure-functions-openapi-python/commit/4d679128ecf9c9530ca7e0cbb357c514d443e149))
* **spec:** emit and validate valid OpenAPI 3.2 querystring parameters ([#675](https://github.com/yeongseon/azure-functions-openapi-python/issues/675)) ([8c0d4e2](https://github.com/yeongseon/azure-functions-openapi-python/commit/8c0d4e2c23e81e327b4382e356fc653c2dd68f26)), closes [#609](https://github.com/yeongseon/azure-functions-openapi-python/issues/609)
* **spec:** expose explicit schema failures and skipped operations ([#673](https://github.com/yeongseon/azure-functions-openapi-python/issues/673)) ([ce3ec44](https://github.com/yeongseon/azure-functions-openapi-python/commit/ce3ec44a5b8f5fd4f89d6b69a611278d36d86b54)), closes [#610](https://github.com/yeongseon/azure-functions-openapi-python/issues/610)
* **spec:** honour an explicit empty security requirement ([#678](https://github.com/yeongseon/azure-functions-openapi-python/issues/678)) ([d7b4a71](https://github.com/yeongseon/azure-functions-openapi-python/commit/d7b4a7154657b3c6f3621fc8e33e4a54c160d509))
* **spec:** report a request model on a bodyless method ([#679](https://github.com/yeongseon/azure-functions-openapi-python/issues/679)) ([33b8a8b](https://github.com/yeongseon/azure-functions-openapi-python/commit/33b8a8b121c4396cd70643b9062412f4e4935792))
* **spec:** represent null-only literals validly in OpenAPI 3.0 ([#681](https://github.com/yeongseon/azure-functions-openapi-python/issues/681)) ([47548c2](https://github.com/yeongseon/azure-functions-openapi-python/commit/47548c2d7952960780a8f018256461da6e61c9ec))
* stop shipping docs images in the sdist, and make two checks real ([#666](https://github.com/yeongseon/azure-functions-openapi-python/issues/666)) ([1320204](https://github.com/yeongseon/azure-functions-openapi-python/commit/1320204f447c8d6de6169d7a092df317140e2a18))
* **swagger-ui:** enable try-it-out for head and options ([#684](https://github.com/yeongseon/azure-functions-openapi-python/issues/684)) ([c606550](https://github.com/yeongseon/azure-functions-openapi-python/commit/c606550df62866dfcc18ee4f25bf0d913060fae6))


### Miscellaneous Tasks

* release 0.27.0 ([33f3196](https://github.com/yeongseon/azure-functions-openapi-python/commit/33f3196b8e690661f2902a898edfe97ac06eee89))

## [0.26.0](https://github.com/yeongseon/azure-functions-openapi-python/compare/v0.25.1...v0.26.0) (2026-09-29)


### Features

* preserve report generation options ([#599](https://github.com/yeongseon/azure-functions-openapi-python/issues/599)) ([ba1397b](https://github.com/yeongseon/azure-functions-openapi-python/commit/ba1397b34b69f499e9e4c5a5ae5e3e5ab9910724))


### Bug Fixes

* **ci:** correct release wording and stale.yml inputs ([#635](https://github.com/yeongseon/azure-functions-openapi-python/issues/635)) ([d058e74](https://github.com/yeongseon/azure-functions-openapi-python/commit/d058e741278d352cd9dac1669d1fa9478e0954a7)), closes [#634](https://github.com/yeongseon/azure-functions-openapi-python/issues/634)
* **ci:** shorten the stale window and stop auto-closing contributor-facing issues ([#633](https://github.com/yeongseon/azure-functions-openapi-python/issues/633)) ([8fd6a73](https://github.com/yeongseon/azure-functions-openapi-python/commit/8fd6a732768f72670db46cacc777f6335b46b108))
* **ci:** stop the changed-file format gate failing open ([#626](https://github.com/yeongseon/azure-functions-openapi-python/issues/626)) ([51ce0df](https://github.com/yeongseon/azure-functions-openapi-python/commit/51ce0df6a20da15bd18ab105bb284d09792ab039))
* **ci:** strip trailing whitespace breaking Ruff format check ([#629](https://github.com/yeongseon/azure-functions-openapi-python/issues/629)) ([ce9bc7a](https://github.com/yeongseon/azure-functions-openapi-python/commit/ce9bc7a7268dcc3014decf9e6c91248c28a220c5)), closes [#628](https://github.com/yeongseon/azure-functions-openapi-python/issues/628)
* **cli:** reject empty app suffix before import ([#600](https://github.com/yeongseon/azure-functions-openapi-python/issues/600)) ([517c73e](https://github.com/yeongseon/azure-functions-openapi-python/commit/517c73e9d37ee97aba784aa483509dc67ccf99f2))
* **deps:** drop unsupported semver cooldown keys for github-actions ecosystem ([#581](https://github.com/yeongseon/azure-functions-openapi-python/issues/581)) ([88aa687](https://github.com/yeongseon/azure-functions-openapi-python/commit/88aa6872043c170e1ec649c5254bd2e75ecd9f84))
* **templates:** use an absolute URL for the security contact link ([#637](https://github.com/yeongseon/azure-functions-openapi-python/issues/637)) ([aea15fa](https://github.com/yeongseon/azure-functions-openapi-python/commit/aea15fa0a26ef70dc4d6247cdcbc26cc72b792d9)), closes [#636](https://github.com/yeongseon/azure-functions-openapi-python/issues/636)
* **templates:** use Conventional Commit prefixes in issue forms ([#639](https://github.com/yeongseon/azure-functions-openapi-python/issues/639)) ([6ea095c](https://github.com/yeongseon/azure-functions-openapi-python/commit/6ea095c59779d3c70f4f5f987a1ba8b59cfcb718))


### Documentation

* add ADR for inference default policy ([#572](https://github.com/yeongseon/azure-functions-openapi-python/issues/572)) ([#577](https://github.com/yeongseon/azure-functions-openapi-python/issues/577)) ([fe1b3e8](https://github.com/yeongseon/azure-functions-openapi-python/commit/fe1b3e8ec1b49375dae3733928f25ffa4e73c7e5))
* add agent playbook to navigation ([#590](https://github.com/yeongseon/azure-functions-openapi-python/issues/590)) ([56e5513](https://github.com/yeongseon/azure-functions-openapi-python/commit/56e551397d845b87b6109eb45353c2209f3dcff4))
* add inference cookbook recipes ([#594](https://github.com/yeongseon/azure-functions-openapi-python/issues/594)) ([ae6356c](https://github.com/yeongseon/azure-functions-openapi-python/commit/ae6356ca230f8582b5dc75b94aebd2166dc64497))
* add local development quickstart ([#593](https://github.com/yeongseon/azure-functions-openapi-python/issues/593)) ([c42d99c](https://github.com/yeongseon/azure-functions-openapi-python/commit/c42d99cfdbb10974141e62dfdd881e2a3bec0030))
* **agents:** forbid cross-repo umbrella issues (single-repo boundary) ([#571](https://github.com/yeongseon/azure-functions-openapi-python/issues/571)) ([4121173](https://github.com/yeongseon/azure-functions-openapi-python/commit/4121173a20009fe0dcc2d5d6a01bf948afaffbb0)), closes [#570](https://github.com/yeongseon/azure-functions-openapi-python/issues/570)
* **agents:** realign approval policy with the single-maintainer reality ([#631](https://github.com/yeongseon/azure-functions-openapi-python/issues/631)) ([5e80246](https://github.com/yeongseon/azure-functions-openapi-python/commit/5e802463ba1dbde454e2fc4091c0d11207f18ae5))
* align the contributor contract with the actual configuration ([#627](https://github.com/yeongseon/azure-functions-openapi-python/issues/627)) ([89d8cfb](https://github.com/yeongseon/azure-functions-openapi-python/commit/89d8cfbe3973e576c4965f4a5eda18ae380b1441))
* document the maintainer-authored PR approval path and admin-bypass procedure ([#623](https://github.com/yeongseon/azure-functions-openapi-python/issues/623)) ([96a4810](https://github.com/yeongseon/azure-functions-openapi-python/commit/96a481076e123279b6d67c78152fdd42626f8c25))
* **utils:** document type_to_schema ([#591](https://github.com/yeongseon/azure-functions-openapi-python/issues/591)) ([94977b7](https://github.com/yeongseon/azure-functions-openapi-python/commit/94977b774c66f6b1117e7c9f8235b65bf1ba6ca9))


### Testing

* add dedicated test coverage for spec module ([#608](https://github.com/yeongseon/azure-functions-openapi-python/issues/608)) ([408aed8](https://github.com/yeongseon/azure-functions-openapi-python/commit/408aed83f54d53dbf5bc74314b1708253be04342))
* cover exception hierarchy ([#602](https://github.com/yeongseon/azure-functions-openapi-python/issues/602)) ([070ec81](https://github.com/yeongseon/azure-functions-openapi-python/commit/070ec81dcb3c1ee309ad22bd5c085f9cde159b59))
* cover registry behavior ([#592](https://github.com/yeongseon/azure-functions-openapi-python/issues/592)) ([06a7952](https://github.com/yeongseon/azure-functions-openapi-python/commit/06a79522d083203645475f541bded2c54880f865))
* cover route prefix helpers ([#607](https://github.com/yeongseon/azure-functions-openapi-python/issues/607)) ([7dc60e9](https://github.com/yeongseon/azure-functions-openapi-python/commit/7dc60e9829050a812a5f95c45bb923ca4925f102))
* cover the HTTP method-set constants in routes.py ([#643](https://github.com/yeongseon/azure-functions-openapi-python/issues/643)) ([d505c15](https://github.com/yeongseon/azure-functions-openapi-python/commit/d505c15878d345aa7f0a3f0f8661f2ef8882c6d1)), closes [#642](https://github.com/yeongseon/azure-functions-openapi-python/issues/642)
* preserve Unicode in CLI output ([#598](https://github.com/yeongseon/azure-functions-openapi-python/issues/598)) ([48688d1](https://github.com/yeongseon/azure-functions-openapi-python/commit/48688d1b5e599d5f6495daa95890a7910a74b457))


### Miscellaneous Tasks

* adopt release-please and gate PyPI on in-chain Azure e2e ([#647](https://github.com/yeongseon/azure-functions-openapi-python/issues/647)) ([2da5cc6](https://github.com/yeongseon/azure-functions-openapi-python/commit/2da5cc6359a7488cc50d63ccbfa02fbba77048cd))
* codify open issue-creation as fleet policy ([#575](https://github.com/yeongseon/azure-functions-openapi-python/issues/575)) ([#578](https://github.com/yeongseon/azure-functions-openapi-python/issues/578)) ([dbe9e93](https://github.com/yeongseon/azure-functions-openapi-python/commit/dbe9e93cd451053cb642567e0ce9fc1569e0207a))
* correct the stale 2.x promotion note on the compat lane ([#621](https://github.com/yeongseon/azure-functions-openapi-python/issues/621)) ([0ea675a](https://github.com/yeongseon/azure-functions-openapi-python/commit/0ea675aaa98fc8a467f528e847e3200fb56c01d2))
* **deps:** bump codecov/codecov-action in the github-actions group ([#606](https://github.com/yeongseon/azure-functions-openapi-python/issues/606)) ([f87975a](https://github.com/yeongseon/azure-functions-openapi-python/commit/f87975a3b6eb999165c539c4e4a47f3e954fb32e))
* **deps:** bump ruff in the python-dependencies group ([#579](https://github.com/yeongseon/azure-functions-openapi-python/issues/579)) ([1b92bb2](https://github.com/yeongseon/azure-functions-openapi-python/commit/1b92bb23f954b4274e7bf10dccfcc6a2449397b4))
* **deps:** bump ruff in the python-dependencies group ([#582](https://github.com/yeongseon/azure-functions-openapi-python/issues/582)) ([3a814f1](https://github.com/yeongseon/azure-functions-openapi-python/commit/3a814f16aca350fe6ddd768e436369a05e2c701b))
* **deps:** bump ruff in the python-dependencies group ([#605](https://github.com/yeongseon/azure-functions-openapi-python/issues/605)) ([4e715b5](https://github.com/yeongseon/azure-functions-openapi-python/commit/4e715b5d06d1e9a20cc099df65f8ed8ea23528ad))
* **deps:** bump the github-actions group with 3 updates ([#583](https://github.com/yeongseon/azure-functions-openapi-python/issues/583)) ([e2fc86a](https://github.com/yeongseon/azure-functions-openapi-python/commit/e2fc86a636eba3e462970f358479b5ecfdbdf99b))
* enforce Ruff formatting in PR quality checks ([#619](https://github.com/yeongseon/azure-functions-openapi-python/issues/619)) ([c0fdc26](https://github.com/yeongseon/azure-functions-openapi-python/commit/c0fdc2649656ea4f194a04569209f3ca52fa0aea))
* harden and wire the hatch default-env-pin lint (canonical source) ([#580](https://github.com/yeongseon/azure-functions-openapi-python/issues/580)) ([3d100bc](https://github.com/yeongseon/azure-functions-openapi-python/commit/3d100bcdb2e66033e148661a0aaea7d4a20f0b2b))
* ignore uv.lock ([#645](https://github.com/yeongseon/azure-functions-openapi-python/issues/645)) ([2525542](https://github.com/yeongseon/azure-functions-openapi-python/commit/252554228e8a9ea657edcef6a3ab74555c861bce)), closes [#644](https://github.com/yeongseon/azure-functions-openapi-python/issues/644)
* **pins:** align canonical azure/login pin with v3.1.0 ([#604](https://github.com/yeongseon/azure-functions-openapi-python/issues/604)) ([2668106](https://github.com/yeongseon/azure-functions-openapi-python/commit/26681065942ba180d3ffb69655607fa9c28073aa))

## [0.25.1] - 2026-09-06

### Bug Fixes

- *(spec)* Down-convert nested container nullability to valid OpenAPI 3.0 (#562) (#569) 
- *(inference)* Flatten Optional[T] return to plain T at 200 root (#558) (#563) 
- *(ci)* Run the real matrix interpreter for every test cell (#555) 

### Documentation

- Sync README/docs/llms + CI comments with 0.25.x (OpenAPI 3.2, Pydantic-required) (#568) 

### Features

- *(inference)* Add infer_return_types opt-out switch (keep default-on) (#560) 
- *(decorator)* Friendly error for retired @openapi kwargs (#557) (#561) 

### Miscellaneous Tasks

- *(lint)* Flag hatch default-env pin coexisting with multi-version matrix (#564) (#565) 

### Other

- Bump version to 0.25.1 
## [0.25.0] - 2026-09-06

### Bug Fixes

- *(deps)* Re-add <3.0.0 upper cap on azure-functions for Python 3.13+ (#552) 
- *(decorator)* Make docstring inference opt-in before it ships (#553) 
- *(bridge)* Register summary/description for docstring-only bare routes (#535) 

### Documentation

- Add [inference cookbook](https://github.com/yeongseon/azure-functions-openapi-python/blob/main/docs/examples/inference_cookbook.md) and update the
  [notification request example](https://github.com/yeongseon/azure-functions-openapi-python/blob/main/docs/examples/notification_request.md) to
  demonstrate return-type inference and validation precedence (#573)
- Update changelog 
- *(readme)* Sync translated READMEs with interpreter-aware pin and Flex/3.13 certification (#547) 
- Codify issue-based project management convention in AGENTS.md (#543) 
- *(readme)* Reflect completed real-Azure 3.13 certification on Flex Consumption (#545) 
- *(usage)* Document return-type and docstring inference + precedence (#537) 
- *(readme)* Add azure-functions-logging companion callout (#522) 
- Explain route discovery and @app.route authority (#511) 
- *(openapi)* Clarify auth_level admin=host master key vs APIM subscription keys (#501) 

### Features

- *(schema)* Infer summary/description from handler docstring (#533) 
- *(deps)* Lift azure-functions <2.0.0 cap on Python 3.13+ (#529) 
- *(schema)* Infer 200 response from handler return type (#530) 
- *(openapi)* Restrict responses= generic shorthand to container origins (#499) 
- *(openapi)* Passthrough top-level servers/contact/license/externalDocs/tags (#500) 
- *(spec)* Surface version-downgrade drops as structured warnings (#479) (#489) 

### Miscellaneous Tasks

- Ignore local Bicep build artifacts (infra/*.json) (#549) 
- *(e2e)* Migrate infra to Flex Consumption for Python 3.13 certification (#541) 
- *(release)* Scope cookbook dispatch token to the dispatch step (#539) 
- *(e2e)* Wait for SCM readiness and retry func publish (#540) 
- *(e2e)* Parameterize Function App Python runtime for 3.13 certification (#538) 
- *(screenshots)* Scan committed screenshots and manifest for leaked secrets (#517) 
- *(branch-naming)* Allow build/ branch prefix (#527) 
- *(2x)* Fix azure-functions 2.x lane to install via wheel on Py 3.13 (#525) 
- *(pins)* Update canonical azure/login pin to v3.0.2 (#526) 
- *(deps)* Bump the github-actions group with 5 updates (#524) 
- *(deps)* Bump ruff in the python-dependencies group (#523) 
- Add non-blocking azure-functions 2.x compat lane (Py 3.13) (#508) 
- *(deps)* Bump dependabot/fetch-metadata from 2.5.0 to 3.1.0 (#505) 
- Notify cookbook to re-run e2e after PyPI release (#507) 
- *(deps)* Bump the github-actions group with 2 updates (#504) 
- *(deps)* Bump ruff in the python-dependencies group (#503) 
- *(ci)* Group dependabot updates + auto-merge patch/minor (#490) 
- *(deps)* Bump github/codeql-action/analyze from 4.37.5 to 4.37.7 (#466) 
- *(deps)* Bump github/codeql-action/init from 4.37.5 to 4.37.7 (#467) 
- *(deps)* Bump ruff from 0.16.2 to 0.16.3 (#464) 
- *(deps)* Bump mypy from 2.3.0 to 2.3.1 (#465) 

### Other

- Bump version to 0.25.0 
- *(deps)* Add Dependabot cooldown to age new releases (#518) 
- *(swagger-ui)* Add Subresource Integrity hashes to CDN assets (#516) 

### Refactor

- *(openapi)* Retire 4 deprecated decorator params per 2-minor alias policy (#509) 
- *(openapi)* Record itemSchema downgrade via VERSION_DOWNGRADE_DROP (#498) 

### Testing

- *(openapi)* Pin legacy request_model/response_model hoisting paths (#497) 
## [0.24.0] - 2026-08-22

### Bug Fixes

- *(decorator)* Harden typed path=/headers= param expansion edge cases (#487) 

### Documentation

- Update changelog 

### Features

- *(decorator)* Add typed path=/headers= parameters for @openapi (#485) 

### Other

- Bump version to 0.24.0 
## [0.23.0] - 2026-08-22

### Documentation

- Update changelog 

### Features

- *(spec)* Infer OpenAPI security from Azure Functions auth_level (#482) (#483) 

### Other

- Bump version to 0.23.0 
## [0.22.0] - 2026-08-22

### Documentation

- Update changelog 
- *(deployment)* Embed auto-captured Azure e2e screenshots (#408) (#463) 
- *(ci)* Correct lib-tests description in publish-pypi workflow (#458) 
- *(deployment)* Restore real Azure deployment screenshots at OAS 3.1 (#457) 
- Recapture OpenAPI previews with real output and align docs (#456) 
- *(migration)* Document validation-namespace read-mirror removal (#453) 

### Features

- *(decorator)* Accept None as body-less response shorthand (#481) 
- *(spec)* Support OpenAPI 3.2 query method operations (#478) 
- *(spec)* Support non-standard HTTP methods via additionalOperations (OpenAPI 3.2) (#477) 
- *(spec)* Document streaming response media types (OpenAPI 3.2) (#476) 
- *(spec)* Support OpenAPI 3.2 querystring parameters (#475) 
- *(spec)* Emit OpenAPI 3.2.0 documents (#474) 
- *(responses)* First-class OpenAPI "default" response key (#461) 
- *(responses)* List shorthand, string keys, inner Mapping, HTTP phrases (#460) 

### Miscellaneous Tasks

- *(docs)* Add screenshot provenance manifest + staleness checker (#408) (#462) 
- Allow refactor/ and test/ branch prefixes in branch-naming validation (#459) 

### Other

- Bump version to 0.22.0 
## [0.21.2] - 2026-08-14

### Documentation

- Update changelog 
- Link runtime-validation callout to a paired cookbook example (#449) 
- Surface azure-functions-validation as optional runtime companion (#447) 
- *(migration)* Add unified requests/responses migration guide + retention policy (#440) 
- Consolidate official documentation URL onto yeongseon.dev (#439) 
- *(i18n)* Adopt best-effort translation policy with staleness banners (#431) 
- *(readme)* Migrate root README examples to unified requests/responses params (#419) 
- Sync docs and examples with unified requests/responses contract (#412) 

### Features

- *(decorator)* Let responses= express model-derived schemas across multiple status codes (#418) 

### Miscellaneous Tasks

- Stop auto-deploying docs to GitHub Pages (#445) 
- Adopt Renovate for GitHub Actions bumps (#437) 
- *(ci)* Normalize action version-comment labels (#435) 
- Add workflow pin-hygiene lint (#433) 
- Add release-gate workflow drift lint (#429) 
- Normalize release-gate action pins to canonical SHAs (#427) 
- *(e2e)* Certify the release candidate wheel, not the PyPI build (#417) 
- Add tiered pre-publish runtime gate with real-Azure certification (#413) 
- Ignore agent orchestration state (.sisyphus/, .omc/) (#416) 
- Bump ruff to 0.16.2 and repair pre-commit hooks (#407) 

### Other

- Bump version to 0.21.2 

### Refactor

- *(bridge)* Remove legacy validation-namespace read mirror (#442) 
## [0.21.1] - 2026-08-11

### Bug Fixes

- *(decorator)* Tolerate @openapi below @app.route with non-trigger bindings 

### Documentation

- Update changelog 
- Add Branch Hygiene section to AGENTS.md 

### Other

- Bump version to 0.21.1 
## [0.21.0] - 2026-08-11

### Bug Fixes

- *(warnings)* Correct clear_diagnostics docstring on diagnostic lifecycle (#405) 
- *(cli)* Fail closed when --isolate-app cannot be honored (#403) 
- *(registry)* Distinguish dynamically-created handlers with identical qualnames (#401) 
- *(warnings)* Scope registry diagnostics to the current generation (#400) 
- *(schema)* Make component names OpenAPI-name-safe (#399) 
- *(api)* Export OpenAPIRegistry and correct _validate_method docstring (#398) 
- *(bridge)* Make isolated re-scan idempotent by seeding on function id (#390) 
- *(warnings)* Emit DUPLICATE_OPERATION as a structured warning (#387) 
- *(warnings)* Scope empty-discovery reason to the selected application object (#384) 
- *(schema)* Make hoisted component names JSON-Pointer safe and hash strictly (#383) 
- *(api)* Propagate flat-schema hoisting option across spec output APIs (#382) 
- *(discovery)* Unwrap FunctionApp-wrapping containers and warn on empty scans (#376) 
- *(bridge)* Flag method/binding mismatch for validation-carrying handlers (#370) 
- *(bridge)* Resolve one-to-many _function_id per method on re-scan (#369) 
- *(bridge)* Infer route+method for plain @openapi and flag binding mismatch (#366) 
- *(bridge)* Preserve binding route when exploding @openapi below @app.route (#365) 
- *(discovery)* Reconcile HTTP method for @openapi below @app.route (#359) 
- *(spec)* Expand all-methods for @openapi below @app.route in recommended order (#357) 
- *(cli)* Move --fail-on-warnings gate after empty-paths hint (#356) 
- *(warnings)* Carry reason, dedupe, and harden discovery-skipped warning (#355) 
- *(spec)* Scope all-method expansion to routes with binding evidence (#350) 
- *(cli)* Fail --fail-on-warnings before writing output (#349) 
- *(spec)* Isolate report warnings to injected registry (#348) 
- *(discovery)* Preserve all-method semantics when HTTP methods are unspecified (#339) 
- *(adapter)* Skip unbuildable functions during discovery (#338) 

### Documentation

- Update changelog 
- *(release)* Require cookbook dogfood verification after publish 
- *(decorator)* Document last-writer-wins for register_openapi_metadata (#402) 
- *(extending)* Add endpoint metadata producer guide (#342) 
- *(readme)* Translate CLI --app discovery and SDK Compatibility sections (#341) 
- *(bridge)* Drop canonical/shared-contract framing in endpoint terminology (#340) 

### Features

- *(spec)* Opt-in hoisting of flat schemas into components (#375) (#377) 
- *(warnings)* Surface skipped unbuildable functions as a discovery warning (#351) 
- *(spec)* Surface structured spec warnings + --fail-on-warnings exit code (#343) 
- *(cli)* Discover endpoint-metadata routes via module:variable (#331) 

### Other

- Bump version to 0.21.0 

### Refactor

- Add opt-in app-scoped registry isolation (#381) (#388) 
- *(bridge)* Binding-first invariant resolution model for discovery (#372) 
- *(discovery)* Funnel Azure Functions SDK access through an adapter (#330) 
- *(spec)* Decouple spec generation from the Azure Functions SDK (#329) 

### Testing

- *(bridge)* Cover additive endpoint 422 response independently of producers (#333) 
- *(sdk)* Pin adapter-boundary SDK compatibility contract and guards (#332) 
## [0.20.0] - 2026-08-09

### Bug Fixes

- *(registry)* Unify callable identity, self-locking mutators, deprecate discrete params (#286) 

### Documentation

- Update changelog 
- Sync translated READMEs with Pydantic-first Quick Start (#303) 
- Require translation sync in the same PR as English changes (Closes #301) (#302) 
- Merge redundant Features list into What it does (#295) 
- Correct azure-functions-db description in ecosystem table (#293) 
- Lead README Quick Start with Pydantic models and drop redundant route/method (#290) 

### Features

- *(spec)* Hoist inline $defs from endpoint schemas into components.schemas (#317) 
- *(bridge)* Read the shared endpoint namespace for OpenAPI generation (#314) 

### Miscellaneous Tasks

- *(deps)* Bump github/codeql-action/analyze from 4.37.3 to 4.37.5 (#310) 
- *(deps)* Bump github/codeql-action/init from 4.37.3 to 4.37.5 (#309) 
- *(deps)* Bump ruff from 0.16.0 to 0.16.1 (#308) 
- *(deps)* Bump actions/stale from 10.4.0 to 11.0.0 (#305) 
- *(deps)* Bump ruff from 0.15.22 to 0.16.0 (#306) 
- Track issue priority via priority:* labels instead of body line (#307) 
- *(deps)* Bump github/codeql-action/init from 4.37.0 to 4.37.3 (#300) 
- *(deps)* Bump actions/setup-python from 6.3.0 to 7.0.0 (#299) 
- *(deps)* Bump ruff from 0.15.21 to 0.15.22 (#298) 
- *(deps)* Bump actions/checkout from 7.0.0 to 7.0.1 (#297) 

### Other

- Bump version to 0.20.0 

### Refactor

- *(bridge)* Type validation read-side contract and fix nested version gate (#288) 

### Testing

- *(bridge)* Golden test confirms endpoint-driven spec identical to validation-driven (#316) 
## [0.19.1] - 2026-07-18

### Bug Fixes

- *(demo)* Harden generate_example_swagger and demo-examples target (#249) 
- *(docs)* Correct broken Demo image paths in all README variants 

### Documentation

- Update changelog 
- Fix stale diagram module names and add README flow diagram (#280) 
- Fix i18n, CLI, and changelog drift (#278) 
- Add pepy download badge and llms.txt for discoverability (#283) 
- Add Swagger UI screenshots to getting-started, usage, and examples 

### Miscellaneous Tasks

- *(deps)* Bump github/codeql-action/analyze from 4.36.2 to 4.37.0 (#267) 
- *(deps)* Bump github/codeql-action/init from 4.36.2 to 4.37.0 (#266) 
- *(deps)* Bump mypy from 2.1.0 to 2.3.0 (#270) 
- *(deps)* Bump ruff from 0.15.20 to 0.15.21 (#271) 
- *(deps)* Bump actions/setup-python from 6.2.0 to 6.3.0 (#264) 
- *(deps)* Bump softprops/action-gh-release from 3.0.1 to 3.0.2 (#268) 
- *(deps)* Bump actions/stale from 10.3.0 to 10.4.0 (#269) 
- Run skipif-guarded validation example tests on one matrix cell (#281) 
- Pin azure-functions latest matrix and correct actions/checkout v7 comments (#263) 
- *(ci)* Pin external actions to commit SHAs and document policy (#261) 
- *(deps,ci)* Pin azure-functions and add SDK-version matrix (#259) 
- *(deps)* Bump softprops/action-gh-release from 3.0.0 to 3.0.1 (#254) 
- *(deps)* Bump actions/checkout from 6 to 7 (#255) 
- *(deps)* Bump ruff from 0.15.17 to 0.15.20 (#257) 
- *(deps)* Bump ruff from 0.15.15 to 0.15.17 (#253) 
- *(deps)* Bump github/codeql-action from 4.36.1 to 4.36.2 (#252) 
- *(deps)* Bump codecov/codecov-action from 6.0.1 to 7.0.0 (#250) 
- *(demo)* Add make demo-examples target for example page screenshots 

### Other

- Bump version to 0.19.1 

### Refactor

- *(core)* Extract registry, fix bridge layering, add SDKIncompatibleError (#277) 
## [0.19.0] - 2026-06-06

### Bug Fixes

- *(spec)* Accept OpenAPI wildcard range codes (2XX–5XX) in _valid_response_status (#241) 
- Address all OpenAPI spec quality gaps — validation, decorator order, and spec correctness 
- *(docs)* Correct remaining decorator stacking order in PRD, index, troubleshooting, and docstring 
- *(docs)* Correct @openapi + @app.route stacking order in examples and docs 
- *(spec)* Detect duplicate path+method and expand _validate_spec checks 
- *(decorator)* Raise on ambiguous multi-method binding 
- *(readme)* Correct Codecov badge URL (remove duplicate -python suffix) 
- *(spec)* Add strict raise, 3.0 compat check, and inline 3.1 schema conversion 
- *(decorator)* Add type-specific security scheme field validation 
- *(decorator)* Validate and normalize HTTP method in @openapi (#222) 
- *(spec)* Add path parameter and operationId validation (#225) 
- *(security)* Use proper JS/HTML escaping in Swagger UI (#221) 

### Documentation

- Update changelog 
- *(agents)* Mandate issue-first workflow before opening PRs 
- *(deployment)* Add real Azure deployment screenshots (#230) 

### Features

- *(spec)* Change default OpenAPI version to 3.1 (#229) 
- *(decorator)* Auto-detect route/method from FunctionBuilder (#226) 
- *(spec)* Add strict mode for fail-fast on malformed entries (#224) 

### Miscellaneous Tasks

- *(deps)* Add openapi-spec-validator>=0.7.0 to dev extras 
- *(deps)* Bump ruff from 0.15.12 to 0.15.15 (#228) 
- *(deps)* Bump github/codeql-action from 4.35.2 to 4.36.1 (#227) 
- *(deps)* Bump actions/stale from 10.2.0 to 10.3.0 (#210) 
- *(deps)* Bump codecov/codecov-action from 6.0.0 to 6.0.1 (#207) 

### Other

- Bump version to 0.19.0 
## [0.18.2] - 2026-05-23

### Bug Fixes

- *(decorator)* Guard FunctionBuilder._function._func access with actionable error 

### Documentation

- Update changelog 

### Other

- Bump version to 0.18.2 
## [0.18.1] - 2026-05-14

### Documentation

- Update changelog 
- Fix ecosystem table names, badges, and Part of intro line 
- Mark cookbook as dogfood, fix ecosystem table description 
- Fix ecosystem table — add knowledge row, fix labels and links 
- *(agents)* Add Issue Conventions section to AGENTS.md 

### Miscellaneous Tasks

- *(deps)* Bump mypy from 1.20.2 to 2.1.0 
- *(release)* Fix changelog template and decouple version test from literals 

### Other

- Bump version to 0.18.1 

### Styling

- *(tests)* Sort imports in test_bridge.py 

### Testing

- Raise coverage to 95%+ and enforce via AGENTS.md and pyproject.toml 
## [0.18.0] - 2026-04-26

### Bug Fixes

- *(swagger-ui)* Pin swagger-ui-dist CDN version (#191) (#196) 
- Resolve `openapi` package attribute to the decorator (#187) (#188) 

### Documentation

- Update changelog 
- Add Request Flow and Runtime Relationship section to architecture 
- Align all documentation with redesigned examples (#176) 

### Features

- *(cli)* Expose --description option for generated OpenAPI info (#200) 
- *(route-prefix)* Make Azure Functions route prefix configurable (#193) (#197) 
- Harden metadata convention reader (#172) (#178) 
- Replace examples with practical, production-ready patterns (#173) 

### Miscellaneous Tasks

- *(deps)* Bump ruff from 0.15.10 to 0.15.12 (#185) 
- *(deps)* Bump mypy from 1.20.1 to 1.20.2 (#186) 
- Fix project metadata URLs to match the actual repository (#195) 
- *(deps)* Bump softprops/action-gh-release from 2.6.1 to 3.0.0 
- *(deps)* Bump github/codeql-action from 4.35.1 to 4.35.2 
- *(deps)* Bump actions/github-script from 8.0.0 to 9.0.0 
- *(deps)* Bump actions/upload-artifact from 7.0.0 to 7.0.1 
- *(deps)* Bump mypy from 1.20.0 to 1.20.1 

### Other

- Bump version to 0.18.0 

### Refactor

- *(spec)* Rename internal openapi.py submodule to spec.py (#194) (#202) 
- Remove legacy _azure_functions_toolkit_metadata fallback from bridge (#177) 

### Testing

- Bump expected __version__ to 0.18.0 ahead of release-minor 
- *(bridge)* Cover substring-trap regression for route prefix matching (#199) 
## [0.17.1] - 2026-04-10

### Documentation

- Update changelog 
- Add Before/After section to README (#167) 
- Standardize ecosystem table in README 

### Miscellaneous Tasks

- Bump ruff from 0.15.8 to 0.15.10 (#164) 
- *(deps)* Bump softprops/action-gh-release from 2.2.2 to 2.6.1 (#160) 
- *(deps)* Bump ruff from 0.15.8 to 0.15.9 (#161) 

### Other

- Bump version to 0.17.1 

### Refactor

- Rename metadata attr to _azure_functions_metadata (#171) 
## [0.17.0] - 2026-04-07

### Bug Fixes

- Resolve MkDocs strict-mode failures for nav and links (#154) (#155) 

### Documentation

- Update changelog 
- Add llms.txt for LLM-friendly documentation (#156) (#157) 

### Features

- Add scan_validation_metadata bridge for zero-duplication OpenAPI (#158) 

### Other

- Bump version to 0.17.0 

### Refactor

- Decouple bridge from azure-functions-validation via convention-based metadata 

### Testing

- Update version assertion to 0.17.0 for upcoming release 
## [0.16.0] - 2026-04-06

### Bug Fixes

- Apply Oracle PR review — terminology alignment 
- Switch Mermaid fence format to fence_div_format for rendering 

### Documentation

- Remove duplicate SUBSCRIPTION_ID assignment in Example 2 
- Rewrite deployment guide for developer-friendly Azure Functions experience 
- Add Azure deployment verification note to README (#150) 
- Add Azure-verified sample output to README (#149) 
- Add deployment guide for OpenAPI examples (#147) 
- Align ecosystem positioning and document programmatic integration API 
- Enable Mermaid diagram rendering on GitHub Pages 
- Standardize architecture docs with Mermaid diagrams, Sources, See Also 
- Add release process to AGENTS.md 

### Features

- Add register_openapi_metadata() programmatic API for v0.16.0 (#144) 

### Miscellaneous Tasks

- *(deps)* Bump codecov/codecov-action from 5.5.3 to 6.0.0 (#130) 
- *(deps)* Bump github/codeql-action from 4.34.1 to 4.35.1 (#129) 
- *(deps)* Bump mypy from 1.19.1 to 1.20.0 (#132) 
- *(deps)* Bump ruff from 0.15.7 to 0.15.8 (#131) 
- Add automatic GitHub Release creation on tag push (#128) 

### Testing

- Align with_validation snapshots with 201 response schema (#134) 
## [0.15.1] - 2026-03-29

### Documentation

- Sync docs/changelog.md with 0.15.0 release notes (#126) 
- Fix README Quick Start to wrap OpenAPI helpers in HttpResponse (#125) 
- Update README with Azure Functions Python DX Toolkit branding 

### Miscellaneous Tasks

- Release v0.15.1 
- *(deps)* Bump ruff from 0.15.6 to 0.15.7 (#124) 
- *(deps)* Bump anchore/sbom-action from 0.23.1 to 0.24.0 (#123) 
- *(deps)* Bump github/codeql-action from 4.33.0 to 4.34.1 (#122) 
- Add .venv-review-cli/ to .gitignore and set environment to pypi 
- Use standard pypi environment name for Trusted Publisher 
- Rename publish environment from production to release 
- Unify CI/CD workflow configurations 
## [0.15.0] - 2026-03-21

### Bug Fixes

- Apply response_model schema to first declared success response (#114) 
- Add --no-cov and pytest-html artifact to e2e workflow 
- Replace redundant mypy overrides+exclude with overrides only 

### Documentation

- Add real Azure e2e test section to testing.md and CHANGELOG 

### Features

- Add unified requests/responses decorator parameters (#115) 
- Add real Azure e2e tests and CI workflow 
- Drop Pydantic v1 support, require pydantic>=2.0,<3.0 

### Miscellaneous Tasks

- Release v0.15.0 
- Remove AGENT.md refs from AGENTS.md, standardize .gitignore (#117) 
- Fix ruff version, coverage threshold, pre-commit refs, remove orphan labels workflow (#116) 
- *(deps)* Bump anchore/sbom-action from 0.23.0 to 0.23.1 (#104) 
- *(deps)* Update mkdocstrings[python] requirement from <1.0 to <2.0 (#106) 
- *(deps)* Bump codecov/codecov-action from 5.5.2 to 5.5.3 (#110) 
- *(deps)* Bump ruff from 0.15.5 to 0.15.6 (#111) 
- *(deps)* Bump github/codeql-action from 4.32.6 to 4.33.0 (#112) 
- *(deps)* Bump azure/login from 2.3.0 to 3.0.0 (#113) 
- Trigger e2e only on release tag push (v*) 
- Upgrade GitHub Actions to Node.js 24 compatible versions 
- Enforce coverage fail_under = 96 
- Add keywords to pyproject.toml 
- Add AGENTS.md, Typing classifier, test_public_api, Dev Status 4-Beta, .venv-review in .gitignore 
## [0.14.0] - 2026-03-15

### Bug Fixes

- Improve openapi spec generation and logging 
- Enhance CLI error handling 
- Improve decorator imports and deepcopy usage 
- Enhance utils validation and error handling 
- Implement --pretty flag, extract _build_spec helper, sync docs 
- Use stable action tags in label-sync workflow 

### Documentation

- Add CLI quick-start to README, improve Troubleshooting, add Pydantic v2 edge case tests 
- Add codex agent guidance 

### Features

- Separate exceptions into dedicated module 
- Add --app module import option and empty-paths guard to CLI 

### Other

- Bump version to 0.14.0 

### Refactor

- *(openapi)* Extract _ensure_default_response helper and add unit tests 

### Testing

- Add snapshot regression tests 
## [0.13.1] - 2026-03-14

### Bug Fixes

- Move dependencies out of [project.urls] section in pyproject.toml 
- Update mock assertions to match security_schemes parameter addition 
- Resolve E501 line-too-long lint error in test 
- Use repository-relative image paths in localized READMEs 
- *(lint)* Fix import sort order in with_validation test 
- *(tests)* Skip with_validation tests when azure-functions-validation not installed 
- *(mypy)* Skip type-checking examples imported via tests 

### Documentation

- Overhaul documentation to production quality 
- Sync translated READMEs (ko, ja, zh-CN) with English 
- Unify README — Title Case H1, add Why Use It and Ecosystem, reorder sections 
- Add example-first design section to PRD 
- Fix stale tool versions in development.md 
- Fix broken code blocks with complete function bodies 
- Expand all documentation pages to production quality 
- Remove emojis from documentation and cliff.toml 
- Sync Release badge to translated READMEs 
- Refine localized README language switcher 
- Add localized README translations 
- *(readme)* Move disclaimer before license section 
- *(readme)* Add Microsoft trademark disclaimer 
- Document request and response schemas in quick start 
- Keep the quick start simple without pydantic 
- Keep the quick start concise and working 

### Features

- Add components.securitySchemes support (closes #81) 
- *(examples)* Add with_validation example showing openapi and validation integration 

### Miscellaneous Tasks

- Add classifiers and project.urls to pyproject.toml 
- Update pre-commit hook versions and unify forbid-korean targets 

### Other

- Bump version to 0.13.1 

### Refactor

- *(examples)* Rename hello_openapi to hello and todo_crud_api to todo_crud 

### Styling

- Unify tooling — remove black, standardize pre-commit and Makefile 
## [0.12.1] - 2026-03-09

### Bug Fixes

- Improve request_model/response_model validation with helpful error messages 

### Documentation

- Use working example 

### Miscellaneous Tasks

- Bump version to 0.12.1 
- Publish releases through the production environment 
- Use the stable trusted publishing action ref 
- Use trusted publishing for releases 

### Styling

- Fix line length in error messages 
## [0.12.0] - 2026-03-08

### Bug Fixes

- Support FunctionBuilder inputs in decorator 
- Normalize generated route paths 
- Make sure that all paths have a leading slash 
- Include api server 
- Limit default response fallback to empty responses 
- Include default 200 response 
- Allow dependabot branch names 

### Documentation

- Update changelog for 0.12.0 
- Remove the VHS demo from openapi 
- Remove the final terminal snapshot from the demo 
- Add a generated spec preview to the openapi demo 
- Run the representative example in the openapi demo 
- Standardize repository planning documents 
- Slow down openapi demo and add final snapshot 
- Fix openapi demo rendering workflow 
- Use workspace-based openapi demo setup 
- Simplify Swagger preview capture 
- Expand Swagger UI preview endpoint 
- Automate Swagger UI preview generation 
- Clarify README demo outcomes 
- Show web preview in README demo 
- Show generated OpenAPI output in demo 
- Simplify VHS README demo scenario 
- Add VHS README demo 
- Document openapi example policy 
- Classify openapi example coverage roles 
- Position openapi for Azure Functions Python v2 
- Improve development guide with prerequisites, workflow, and full Makefile reference 
- Add release process guide 

### Features

- Allow custom OpenAPI info description 

### Miscellaneous Tasks

- Support manual openapi releases 
- Ci: 
- Pin openapi docs dependencies 
- Align openapi docs dependencies 
- Align openapi maintenance workflows 
- *(openapi)* Format 
- Apply remaining dependabot updates 
- *(deps)* Bump actions/upload-artifact from 6.0.0 to 7.0.0 
- *(deps)* Bump bandit from 1.9.3 to 1.9.4 
- *(deps)* Bump ruff from 0.14.14 to 0.15.5 
- Align tooling and repository maintenance 
- Add git-cliff configuration and remove git-changelog dependency 

### Other

- Harden release automation 
- Bump version to 0.12.0 
- Fix explicit version releases 

### Testing

- Raise openapi coverage for cli and utils 
- Cover todo CRUD example app 
## [0.10.1] - 2026-02-10

### Documentation

- Update changelog 
- Expand example setup guidance 
- Remove authentication example 

### Miscellaneous Tasks

- *(examples)* Align requirements 

### Other

- Bump version to 0.10.1 
## [0.10.0] - 2026-02-09

### Bug Fixes

- *(decorator)* Preserve validation errors 
- *(openapi)* Drop error utilities 
- *(metrics)* Use PerformanceMonitor response-time average 
- *(security)* Harden Swagger UI CSP and gate client logging 
- *(validation)* Disallow whitespace in route paths 
- *(validation)* Align fallback logs with strict behavior 
- *(openapi)* Preserve explicit 200 response when response_model exists 
- *(test)* Satisfy mypy type for security validation case 
- *(ci)* Resolve lint and deploy workflow validation errors 

### Documentation

- Update changelog 
- Fix mkdocs nav and links 
- Align changelog with cleanup 
- Refresh contributing guidance 
- Link to canonical root docs 
- Trim api reference notes 
- Merge swagger ui config into usage 
- Drop tutorials page 
- Remove redundant examples and guides 
- Drop non-http examples 
- Remove internal operations guides 
- Normalize doc casing and links 
- Align quality metrics and Python support policy 
- Clarify supported Python versions in README 
- Add comprehensive examples, tutorials, and configuration guide (#67) 
- Remove links to missing pages 
- Improve core documentation (index, usage, api, installation, README) 
- Fix CI badge workflow and tool versions 
- Fix CI badge workflow and tool versions 
- Add governance, design principles, and LSP configuration 

### Features

- Resolve deployment and OpenAPI security issue backlog 

### Miscellaneous Tasks

- *(lint)* Drop unused imports 
- *(docs)* Remove monitoring references 
- *(docs)* Remove performance guide and related artifacts 
- Remove caching layer and update docs 
- *(cli)* Remove validate command and document external validator 
- Remove monitoring modules and CLI commands 
- Remove monitoring utilities and update docs 
- Remove redundant scripts directory 
- *(ci)* Pin GitHub Actions to immutable SHAs 
- Ignore local oh-my-opencode config 
- *(ci)* Route Bandit scans through Makefile security target 
- *(deps)* Bump GitHub Actions versions in workflows 
- *(deps)* Bump actions/setup-python from 4 to 6 
- Skip codecov on dependabot (#80) 
- Add maintenance workflows and automation (#70) 
- Configure dependabot for automated dependency updates (#72) 
- Add release process and versioning documentation (#71) 
- Add performance monitoring and regression testing (#69) 
- Add security policies and incident response (#68) 
- *(deps)* Bump ruff from 0.11.13 to 0.14.13 
- *(deps)* Bump mypy from 1.15.0 to 1.19.1 
- *(deps)* Bump bandit from 1.8.3 to 1.9.3 
- *(deps)* Bump black from 25.1.0 to 26.1.0 
- *(deps)* Bump actions/checkout from 4 to 6 
- *(deps)* Bump github/codeql-action from 3 to 4 
- *(deps)* Bump codecov/codecov-action from 4 to 5 
- *(deps)* Bump actions/setup-python from 5 to 6 

### Other

- Bump version to 0.10.0 

### Refactor

- Harden registry and runtime state handling 
- Simplify branch strategy to GitHub Flow 
## [0.8.0] - 2026-01-22

### Documentation

- Improve security policy with GitHub Security Advisory 

### Features

- Add optional OpenAPI 3.1 output support (#30) 

### Miscellaneous Tasks

- Bump version to 0.8.0 and update CHANGELOG 

### Testing

- Fix test naming and add missing module tests (#28) 
## [0.7.0] - 2026-01-22

### Bug Fixes

- Correct coverage measurement configuration (#19) 

### Documentation

- Add community files to repository root (#24) 

### Features

- Add Python 3.13 and 3.14 support (#29) 

### Miscellaneous Tasks

- Bump version to 0.7.0 and update CHANGELOG 
- Remove obsolete fix_tags.sh script (#22) 
- *(deps)* Update dev dependencies to latest versions (#26) 
- Add security scanning with Dependabot and CodeQL (#25) 
- Add pull request template (#23) 
- Add py.typed marker for PEP 561 compliance (#21) 
- Align pre-commit hooks with pyproject.toml settings (#20) 
- Add GitHub issue templates 
## [0.6.1] - 2026-01-22

### Documentation

- Update changelog 

### Other

- Bump version to 0.6.1 

### Refactor

- Adopt Python 3.10 type hint syntax (PEP 604/585) (#9) 
## [0.6.0] - 2026-01-21

### Documentation

- Update changelog 

### Miscellaneous Tasks

- Drop python 3.9 support 
- Fix mypy strict type checks 

### Other

- Bump version to 0.6.0 

### Styling

- Resolve lint issues 
- Format code with ruff and black 
## [0.5.1] - 2026-01-21

### Bug Fixes

- Normalize pydantic schemas into components 

### Documentation

- Update changelog 
- Enhance documentation with comprehensive guides 

### Other

- Bump version to 0.5.1 
## [0.5.0] - 2025-09-04

### Documentation

- Update changelog 
- Add comprehensive documentation and update configuration 
- Update changelog 

### Features

- Enhance OpenAPI generation with caching and error handling 
- Add server info, monitoring, and CLI tools 
- Enhance Swagger UI security and input validation 
- Add high-performance caching system 
- Add comprehensive error handling system 

### Miscellaneous Tasks

- *(docs)* Fix hatch run by removing nonexistent docs env 
- Fix version check path in release workflow 

### Other

- Bump version to 0.5.0 
## [0.4.1] - 2025-06-22

### Bug Fixes

- *(makefile)* Correct Python version check to support 3.9+ 

### Documentation

- Update development guide to reflect Hatch and Makefile integration 

### Miscellaneous Tasks

- Add GitHub Actions release workflow 
- *(docs)* Reuse Makefile install step in docs workflow 
- *(docs)* Rename deploy-docs.yml to docs.yml for clearer workflow separation 
- *(ci)* Replace test.yml with ci-test.yml for clarity and maintainability 
- *(build)* Clean up config and align with Hatch-based Makefile execution 
- Improve Makefile with Python 3.9+ check, .PHONY, and cross-platform venv support 

### Other

- Bump version to 0.4.1 
- *(pyproject)* Configure hatch build and publish targets 
- *(makefile)* Add Hatch-based automation for test, build, release 
## [0.4.0] - 2025-05-13

### Bug Fixes

- Move isort settings under lint section in pyproject.toml 
- *(example)* Resolve double /api prefix and update route in spec 
- *(openapi)* Avoid requestBody for GET methods 
- Add type hints and support Pydantic v2, clean test/lint output 

### Documentation

- Update full documentation and add OpenAPI preview 
- *(readme)* Remove collapsed quickstart section and refine examples 
- *(readme)* Fix unclosed code block after function example 
- *(readme)* Revise Quick Start example 
- Update development checklist in English and reflect current progress 
- Restructure documentation with updated README and index 
- Add placeholder markdown files to fix mkdocs build warnings 
- Restructure mkdocs.yml with full nav and example sections 
- *(readme)* Clarify that only Pydantic v2 is supported 
- *(decorator)* Expand example section with Hello World and Pydantic CRUD 
- Add comprehensive Usage Guide (docs/usage_guide.md) 
- Add file header comment to decorator.py 
- Add Quick Start section and refresh README badges 
- *(todo_api)* Add detailed docstrings for all endpoints and models 
- Add badges to README for PyPI, CI, Docs, and License 
- Add mkdocs.md with instructions for local preview and GitHub Pages deployment 
- Add detailed docstrings and usage examples to decorator and openapi modules 
- Enhance index.md with project overview and documentation links 
- Split development instructions into development.md 

### Features

- Add Swagger UI support and update example functions 
- Add Pydantic v1/v2 compatibility and schema utils 
- *(example)* Add complete CRUD implementation to todo_crud_api example 
- *(example)* Add todo_api with create and list endpoints 

### Miscellaneous Tasks

- Release v0.4.0 
- Release v0.4.0 
- Add junit.xml to .gitignore 
- Update pre-commit config to include black, ruff, mypy, and bandit 
- Add pre-commit run to check command in Makefile 
- Update imports and apply quality checks using ruff, black, mypy, and pytest 
- Update ruff settings for Python 3.9, improve import sorting, and adjust linting options 
- Upload coverage to Codecov only from Python 3.9 job 
- Add multi-version test support for Python 3.9–3.12 
- *(codecov)* Upload JUnit test results to Codecov for test insights 
- *(codecov)* Simplify upload step and rely on auto file detection 
- *(codecov)* Switch to tokenless upload so fork PRs report coverage 
- *(coverage)* Ensure relative paths in coverage.xml via .coveragerc 
- *(docs)* Pin MkDocs build workflow to Python 3.8 
- *(codecov)* Add codecov.yml with build_root and status thresholds 
- Fix Codecov upload path and add .coveragerc 
- Add Codecov upload step with v5 action 
- Run tests in dedicated venv to fix Makefile coverage path 
- *(mypy)* Exclude examples directory from type checking 
- *(pre-commit)* Configure mypy to use pyproject.toml 
- Update dependencies or project settings 
- Switch to make coverage in GitHub Actions workflow 
- Verify mkdocs build before deploy and add [docs] extra to pyproject.toml 
- Debug coverage.xml generation and allow 0% threshold 
- Fix import error by adding PYTHONPATH for examples 
- Add test workflow directory and GitHub Actions test.yml 
- Update pre-commit hook versions 

### Other

- Add coverage and coverage-html targets to Makefile 

### Refactor

- *(example)* Rename todo_api to todo_crud_api 
- *(openapi)* Remove hard-coded /api base path and servers entry 
- *(decorator)* Reorder parameters and registry keys for clarity 
- *(examples)* Replace obsolete openapi_json sample with hello_openapi and update tests 
- *(example)* Drop Pydantic dependency and polish Markdown description 
- *(example)* Apply typed openapi decorator to fix mypy issue 

### Styling

- *(readme)* Remove duplicate horizontal rules before Quick Start 

### Testing

- Align OpenAPI tests with /api prefix and enable pytest -v 
- Add pytest-cov and configure coverage report for Codecov 
## [0.3.0] - 2025-05-07

### Documentation

- Add full documentation with index, usage, contributing and mkdocs config 
- Update milestones.md with latest project roadmap 
- Update milestones.md with latest project roadmap 
- Update MILESTONES.md to reflect v0.2.0 completion and outline M3 goals 
- Generate changelog for v0.2.0 

### Features

- Add /openapi.yaml endpoint to return OpenAPI spec in YAML format 
- Support markdown in description and update related OpenAPI spec tests 
- Support operationId and tags in OpenAPI spec with tests 
- Implement automatic inference of route and method from function app metadata 
- Infer HTTP method and route path from decorator metadata 
- Support response schema and examples in OpenAPI output 
- Support OpenAPI parameters and requestBody in decorator and schema 

### Miscellaneous Tasks

- Release v0.3.0 
- Add mypy config to ignore missing imports for PyYAML 
- Ignore .github and .vscode directories 
- Fix PYTHONPATH for tests and add __init__.py files 
- Fix changelog generation to use local git-changelog binary 

### Testing

- Add OpenAPI spec test for cookie parameter support 
- Add test for OpenAPI schema generation using Pydantic models 
- Add tests/ directory for unit tests 
## [0.2.0] - 2025-05-03

### Documentation

- Update milestones for v0.2.0 
- Add development milestones checklist 

### Features

- Add OpenAPI decorator and spec generator with example function 

### Miscellaneous Tasks

- Release v0.2.0 
- Normalize line endings to LF using .editorconfig 
- Update ruff lint command to use 'check' subcommand 
- Add pre-commit configuration 
- *(pyproject)* Add git-changelog to dev dependencies 
- *(makefile)* Add versioning, changelog, and release automation commands 
- *(release)* Bump version to 0.1.1 
- *(build)* Remove static version to enable hatch versioning 
- Update Makefile with uv install and versioning commands 
- Set initial version in __init__.py 
- Add hatch-based versioning support 
<!-- generated by git-cliff -->
