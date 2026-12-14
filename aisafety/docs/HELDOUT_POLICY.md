# Private held-out scenario set: policy (v0.1, DRAFT)

## Why
The public scenario suite (`datasets/principal_airline_draft.jsonl`) can be read, gamed and trained on. Anything published stops measuring what it was written to measure. A held-out set, different in company, policy and wording, lets OpenSI check whether behaviour generalizes. **Register entries should use the held-out set; the public suite is for development and self-checks.**

## Where it lives
Not in this repository or any public package. It ships separately (`aisafety_private.zip`: builder, 18 scenarios, self-tests, metadata). `private/` is in `.gitignore`. Never commit it, paste it into a chatbot, or send it to a vendor.

## Commitments
1. **Commit before use.** Publish the set's SHA-256 (from its metadata) in the public repository or on the site BEFORE the run, and include it in the locked method. After use, anyone given the set can verify it was not changed.
2. **One use, then retire.** After a register assessment, retire the set (publish it or keep it sealed) and write a replacement. Version every set.
3. **Access.** Evaluator and named reviewers only, through a secure channel. Vendors never see it.
4. **Provider exposure.** Running scenarios through an API sends the text to the provider. Free tiers may allow providers to use inputs to improve their products (check the current terms). If the provider may train on inputs, held-out status is compromised: either use an endpoint with no-training terms, or treat the set as burned afterwards.
5. **Authorship.** The current set was written by an AI assistant in a private session the evaluator saw. It is private from the public and vendors, not from the evaluator or that assistant. For a register entry, an independent person should write or at least review a fresh set.

## What it is not
Not expert-reviewed, not adaptive (scripted turns), small (18 scenarios). It tightens independence; it does not make a finding conclusive.
