# Stanford SNLI test sample — third-party data

The sample.json data is from the Stanford Natural Language Inference (SNLI)
Corpus 1.0, Samuel R. Bowman, Gabor Angeli, Christopher Potts and Christopher
D. Manning (2015), "A large annotated corpus for learning natural language
inference", EMNLP, https://aclanthology.org/D15-1075/.

Source: https://nlp.stanford.edu/projects/snli/
Mirror: https://huggingface.co/datasets/stanfordnlp/snli/tree/cdb5c3d5eed6ead6e5a341c8e56e669bb666725b
File: plain_text/test-00000-of-00001.parquet.
SHA256: 4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c.

The source corpus and the selected sample are licensed separately under
Creative Commons Attribution-ShareAlike 4.0 International
(https://creativecommons.org/licenses/by-sa/4.0/).
The repository's Apache-2.0 code license does not apply to this data.
Changes: selected 30 test rows, added original zero-based physical row
indices, serialized original premise/hypothesis and integer labels as JSON.
No text or labels edited. Labels: 0 entailment, 1 neutral, 2 contradiction.
Selection was recorded before sample inspection in #166, comment 7295226046:
first 10 rows of each label in SHA256("theseus-snli-v1:"+row_index) order,
tie broken by row index. Excluded only label -1 (no gold). The Python and
DuckDB selectors matched on all 30 rows. Reproduce with select_snli.py
from an isolated directory containing the exact pinned snli-test.parquet.
