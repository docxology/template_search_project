# Literature-search developer reference

Use this index to find the source, scripts, and inputs behind a search
result or generated report. The [architecture guide](../architecture.md)
shows how the project delegates common retrieval and citation work to Template.

| What you are tracing | Start here |
| --- | --- |
| Standard query orchestration | [`run_literature_pipeline`](../../src/template_search_project/pipeline/pipeline.py) and [configuration](../configuration.md) |
| Per-keyword search and selection | [`run_deep_search`](../../src/template_search_project/search/deep_search.py) and [source reference](src.md) |
| The order of analysis, report composition, figures, and manuscript hydration | [Script reference](scripts.md) and [rendering pipeline](../rendering_pipeline.md) |
| Offline runs and corpus input ownership | [Data reference](data.md) and [offline quickstart](../quickstart.md) |
| Expected report, bibliography, or dashboard paths | [Output conventions](../output_conventions.md) |
| Offline fixture and pipeline checks | [Test reference](tests.md) and [testing philosophy](../testing_philosophy.md) |

## Check configuration and script order

After following the [offline setup](../quickstart.md), use this focused check
from the registered project checkout.

```sh
uv run --no-sync pytest tests/test_config.py tests/test_script_order.py
```

The quickstart also documents the full offline coverage gate and the
separate Template commands for rendering and validation.
