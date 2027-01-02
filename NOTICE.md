# Third-party material

## Amazon Berkeley Objects

Product data, images and 3D models: **Amazon.com**.
Dataset built by Matthieu Guillaumin, Thomas Dideriksen, Kenan Deng, Himanshu Arora (Amazon.com), Jasmine Collins and Jitendra Malik (UC Berkeley).
Licence: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).
Source: https://registry.opendata.aws/amazon-berkeley-objects/, accessed on 1 January 2027.

Changes made by Specora:

- English listings were selected, repeats were grouped, units were converted, and specifications were read from the listing text.
- Product pictures are resized for display and set on a tinted stage.
- The home page scenes are new renders of the dataset's 3D models, with the studio, lighting, camera and the lamp's glow set by Specora. They show an armchair (item B07P5LMG21, `frontend/assets/cinema`, `frontend/public/cinema`), and a table lamp and three dining chairs (`frontend/assets/scenes`; items B0825DWMTT, B0853QJ6VS, B0857JM2NC and B0857JWY13).
- `data/abo-sample` holds 1,016 original records with only their key order changed.

Amazon and UC Berkeley do not endorse this project.

## Amazon Shopping Queries Dataset (ESCI)

https://github.com/amazon-science/esci-data, Apache License 2.0. Used only to measure search. Not included here and never shown in the shop.

## Fonts

Newsreader and Manrope, SIL Open Font License 1.1. The licences are beside the font files.

## Embedding model

`BAAI/bge-small-en-v1.5`, MIT License. Downloaded during setup, not included here.
