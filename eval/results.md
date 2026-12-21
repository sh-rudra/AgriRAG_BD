# Retrieval evaluation

Evaluation is deterministic and makes no paid LLM calls. Citation syntax/ID mapping is covered by tests; answer faithfulness still requires human review.

| Model | hit@5 overall | Bangla | English | Cross-lingual | OOS abstention | In-scope answered | Citation-ID validity* | Mean retrieval | p95 retrieval | Index load |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| intfloat/multilingual-e5-small | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 70.0% | 100.0% | 37.3 ms | 34.7 ms | 15369.0 ms |
| Qwen/Qwen3-Embedding-0.6B | 95.0% | 87.5% | 100.0% | 66.7% | 100.0% | 90.0% | 100.0% | 671.5 ms | 1045.4 ms | 6118.3 ms |

*Citation-ID validity uses a deterministic cited fixture and the production validator; it does not measure LLM faithfulness.

## Per-question results

### intfloat/multilingual-e5-small

| ID | Hit | Abstained | Top score | Latency |
|---|---:|---:|---:|---:|
| rice-bn-01 | True | False | 0.9083 | 286.5 ms |
| rice-bn-02 | True | False | 0.8742 | 28.2 ms |
| rice-bn-03 | True | False | 0.8763 | 28.8 ms |
| rice-bn-04 | True | False | 0.8902 | 26.1 ms |
| rice-bn-05 | True | False | 0.8668 | 22.2 ms |
| rice-en-01 | True | True | 0.8199 | 27.0 ms |
| rice-en-02 | True | True | 0.784 | 25.8 ms |
| potato-en-01 | True | False | 0.8873 | 29.2 ms |
| potato-en-02 | True | False | 0.8512 | 28.9 ms |
| potato-en-03 | True | False | 0.88 | 26.0 ms |
| potato-en-04 | True | False | 0.9075 | 28.4 ms |
| potato-en-05 | True | False | 0.8696 | 26.0 ms |
| potato-en-06 | True | True | 0.8175 | 26.1 ms |
| potato-en-07 | True | False | 0.8785 | 23.1 ms |
| potato-bn-01 | True | True | 0.8109 | 22.3 ms |
| potato-bn-02 | True | True | 0.8107 | 25.6 ms |
| soil-en-01 | True | False | 0.8315 | 27.1 ms |
| soil-en-02 | True | False | 0.8813 | 23.9 ms |
| soil-en-03 | True | False | 0.8745 | 22.4 ms |
| soil-bn-01 | True | True | 0.7838 | 34.7 ms |
| oos-01 | None | True | 0.7335 | 19.5 ms |
| oos-02 | None | True | 0.8262 | 28.1 ms |
| oos-03 | None | True | 0.771 | 30.1 ms |
| oos-04 | None | True | 0.7487 | 30.1 ms |

### Qwen/Qwen3-Embedding-0.6B

| ID | Hit | Abstained | Top score | Latency |
|---|---:|---:|---:|---:|
| rice-bn-01 | True | False | 0.8181 | 1210.6 ms |
| rice-bn-02 | True | False | 0.7587 | 1045.4 ms |
| rice-bn-03 | True | False | 0.7278 | 956.9 ms |
| rice-bn-04 | True | False | 0.6612 | 926.5 ms |
| rice-bn-05 | True | False | 0.5497 | 710.4 ms |
| rice-en-01 | True | False | 0.5186 | 566.0 ms |
| rice-en-02 | True | True | 0.3451 | 565.6 ms |
| potato-en-01 | True | False | 0.7737 | 580.9 ms |
| potato-en-02 | True | False | 0.7299 | 571.4 ms |
| potato-en-03 | True | False | 0.6945 | 494.8 ms |
| potato-en-04 | True | False | 0.7774 | 504.2 ms |
| potato-en-05 | True | False | 0.7197 | 567.6 ms |
| potato-en-06 | True | False | 0.5878 | 558.4 ms |
| potato-en-07 | True | False | 0.7214 | 561.6 ms |
| potato-bn-01 | True | False | 0.3913 | 770.2 ms |
| potato-bn-02 | True | True | 0.3273 | 658.5 ms |
| soil-en-01 | True | False | 0.5666 | 555.7 ms |
| soil-en-02 | True | False | 0.7453 | 583.2 ms |
| soil-en-03 | True | False | 0.6993 | 546.4 ms |
| soil-bn-01 | False | False | 0.3631 | 910.3 ms |
| oos-01 | None | True | 0.1778 | 468.7 ms |
| oos-02 | None | True | 0.2401 | 512.9 ms |
| oos-03 | None | True | 0.2788 | 716.4 ms |
| oos-04 | None | True | 0.3525 | 574.2 ms |
