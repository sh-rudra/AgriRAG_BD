# Retrieval evaluation

Evaluation is deterministic and makes no paid LLM calls. Citation syntax/ID mapping is covered by tests; answer faithfulness still requires human review.

| Model | hit@5 overall | Bangla | English | Cross-lingual | OOS abstention | In-scope answered | Citation-ID validity* | Mean retrieval | p95 retrieval | Index load |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| intfloat/multilingual-e5-small | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 90.0% | 100.0% | 34.1 ms | 49.3 ms | 12582.5 ms |
| Qwen/Qwen3-Embedding-0.6B | 95.0% | 87.5% | 100.0% | 66.7% | 100.0% | 90.0% | 100.0% | 809.4 ms | 1119.4 ms | 6124.7 ms |

*Citation-ID validity uses a deterministic cited fixture and the production validator; it does not measure LLM faithfulness.

## Per-question results

### intfloat/multilingual-e5-small

| ID | Hit | Abstained | Top score | Latency |
|---|---:|---:|---:|---:|
| rice-bn-01 | True | False | 0.9083 | 83.6 ms |
| rice-bn-02 | True | False | 0.8742 | 40.5 ms |
| rice-bn-03 | True | False | 0.8763 | 49.3 ms |
| rice-bn-04 | True | False | 0.8902 | 39.8 ms |
| rice-bn-05 | True | False | 0.8668 | 36.7 ms |
| rice-en-01 | True | False | 0.8199 | 28.8 ms |
| rice-en-02 | True | True | 0.784 | 25.4 ms |
| potato-en-01 | True | False | 0.8873 | 28.2 ms |
| potato-en-02 | True | False | 0.8512 | 24.2 ms |
| potato-en-03 | True | False | 0.88 | 27.8 ms |
| potato-en-04 | True | False | 0.9075 | 26.8 ms |
| potato-en-05 | True | False | 0.8696 | 27.0 ms |
| potato-en-06 | True | False | 0.8175 | 30.6 ms |
| potato-en-07 | True | False | 0.8785 | 25.4 ms |
| potato-bn-01 | True | False | 0.8109 | 30.6 ms |
| potato-bn-02 | True | False | 0.8107 | 48.2 ms |
| soil-en-01 | True | False | 0.8315 | 39.1 ms |
| soil-en-02 | True | False | 0.8813 | 29.6 ms |
| soil-en-03 | True | False | 0.8745 | 33.8 ms |
| soil-bn-01 | True | True | 0.7838 | 42.6 ms |
| oos-01 | None | True | 0.7335 | 30.5 ms |
| oos-02 | None | True | 0.8262 | 26.7 ms |
| oos-03 | None | True | 0.771 | 23.8 ms |
| oos-04 | None | True | 0.7487 | 18.6 ms |

### Qwen/Qwen3-Embedding-0.6B

| ID | Hit | Abstained | Top score | Latency |
|---|---:|---:|---:|---:|
| rice-bn-01 | True | False | 0.8181 | 1115.2 ms |
| rice-bn-02 | True | False | 0.7587 | 1025.2 ms |
| rice-bn-03 | True | False | 0.7278 | 985.0 ms |
| rice-bn-04 | True | False | 0.6612 | 1053.5 ms |
| rice-bn-05 | True | False | 0.5497 | 1001.1 ms |
| rice-en-01 | True | False | 0.5186 | 626.2 ms |
| rice-en-02 | True | True | 0.3451 | 678.7 ms |
| potato-en-01 | True | False | 0.7737 | 702.6 ms |
| potato-en-02 | True | False | 0.7299 | 649.0 ms |
| potato-en-03 | True | False | 0.6945 | 579.3 ms |
| potato-en-04 | True | False | 0.7774 | 507.1 ms |
| potato-en-05 | True | False | 0.7197 | 600.9 ms |
| potato-en-06 | True | False | 0.5878 | 617.6 ms |
| potato-en-07 | True | False | 0.7214 | 547.7 ms |
| potato-bn-01 | True | False | 0.3913 | 1042.8 ms |
| potato-bn-02 | True | True | 0.3273 | 1119.4 ms |
| soil-en-01 | True | False | 0.5666 | 892.4 ms |
| soil-en-02 | True | False | 0.7453 | 844.6 ms |
| soil-en-03 | True | False | 0.6993 | 652.4 ms |
| soil-bn-01 | False | False | 0.3631 | 1277.3 ms |
| oos-01 | None | True | 0.1778 | 638.9 ms |
| oos-02 | None | True | 0.2401 | 594.5 ms |
| oos-03 | None | True | 0.2788 | 845.0 ms |
| oos-04 | None | True | 0.3525 | 828.3 ms |
