# IFEval adapter notes

`scorers.py` implements the strict and loose prompt/instruction checks for the IFEval instruction IDs enabled by the upstream registry at the revision pinned in `registry/locks.json`. The rule source is the Google Research `instruction_following_eval` package:

<https://github.com/google-research/google-research/tree/98ace6a114111c2a4dbbf6e4eb085d78622fb781/instruction_following_eval>

The upstream checker is Apache-2.0 licensed. This project implements a small local adapter and does not vendor that package. Language detection uses `langdetect`; Punkt sentence and word tokenization use NLTK. Install the pinned Python package versions from `requirements-ifeval.txt` and download NLTK's `punkt` resource for those rule types. The remaining implemented rules use Python's standard library.

The adapter uses the supplied instruction arguments and does not randomize missing arguments. Missing or unknown rule metadata is invalid rather than silently receiving a different rule. Language detection is seeded for deterministic local scoring; undetectable text follows the upstream checker's pass behavior. Synthetic tests cover the adapter contract, not a row-by-row comparison with the upstream scorer.
