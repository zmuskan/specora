# Amazon Berkeley Objects, a small sample

1,016 original records, chosen by `backend/scripts/make_abo_sample.py`, for the tests and the evaluation.
908 of them become products. The rest must be left out: shoes, jewellery, food, records with no English
title or no picture, and repeats.

- `listings.jsonl.gz`: the records themselves. Only the order of their keys was changed.
- `images.csv.gz`: the matching rows of the dataset's image index. The pictures are not copied here.

Product data, images and 3D models: Amazon.com. Dataset built by Matthieu Guillaumin, Thomas Dideriksen,
Kenan Deng, Himanshu Arora (Amazon.com), Jasmine Collins and Jitendra Malik (UC Berkeley).
Licence: [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
Source: <https://registry.opendata.aws/amazon-berkeley-objects/>, accessed on 1 January 2027.
