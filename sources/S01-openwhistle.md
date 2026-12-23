---
id: S01
title: OpenWhistle, a large-scale longitudinal dataset and benchmark of bottlenose dolphin vocalizations
stewards: Faadil Mustun, Chiara Semenzin, Roberto Dessi, Pablo Robin Guerrero, Pierre Orhan, Alexis Emanuelli, Emanuele Rossi, Yair Lakretz, Gonzalo de Polavieja, German Sumbre (recordings at Dolphin Reef, Eilat)
year: 2026
link: https://github.com/sumbre-lab/OpenWhistle · https://huggingface.co/collections/dolphinteam/neurips26-openwhistle-6a2ac4d02f951a035d8329dd · arXiv 2609.34839
version: Classification dataset revision 1026daf811f1f134d98a977e0cdd1e1129692497; detection dataset revision c2e89807b51142e106b76d486f4cf620ec63c1fb (the revisions pinned by the OpenWhistle benchmark); Pretraining dataset revision 54c553f64910e23a8d4d65365d9bb87248b5ccf6 (used by H14)
terms: Datasets, model weights, figures and results CC BY 4.0 (LICENSE-DATA in the OpenWhistle repository); code MIT
access: Open download from Hugging Face
cite: Mustun et al. (2026). OpenWhistle: A Large-Scale Longitudinal Dataset and Benchmark of Bottlenose Dolphin Vocalizations. NeurIPS 2026 Datasets and Evaluations Track. arXiv:2609.34839
---
About 180,000 whistles (114 hours) recorded 2019 to 2024 from a stable pod of five dolphins (Luna, Nana, Nikita, Neo and the visitor Yosefa) in a semi-natural enclosure open to the sea. 8,354 whistles are expert-labeled into 7 signature and 3 non-signature types; the labeled whistles were recorded between 2019-11-13 and 2020-03-12 in 261 sessions, and the later years appear only in the unlabeled Pretraining subset. Benchmark splits are fixed and separate recording sessions. Subsets on the Hub: Pretraining, Classification-Finetuning (configs unbalanced and balanced), Detection-Finetuning (0.5 s windows, 7 labels) and CNN. Raw recordings were 96 kHz.

**Pretraining subset, as read for H14 (2026-12-22).** 31,780 continuous mono segments at 96 kHz (114.3 h, mean 13 s, usually several whistles each) from 2019, 2020, 2021, 2023 and 2024, with start and end time in the recording, year and hydrophone. There are no whistle labels, no session names and no dates. Most of it is from 2021 (16,196 segments) and 2023 (10,940). Only 2,638 segments are from 2019 and 2020, the period of the labeled whistles, and they are spread over 138 of the 142 `train` shards. The mix of whistle shapes differs strongly between 2019 to 2020 and later years; see [T02, H14](../theories/current/whistle-replies.md#continuous-audio-h14-2026-12-22).

**Caller identity (H28).** Mustun et al., [OpenWhistle, Figures 1B and 5B](https://sumbre-lab.github.io/assets/papers/openwhistle-paper.pdf?v=20261113#page=15), distinguish the five animals present during the study from former members Dana and Shy. The labels `SW_Dana` and `SW_Shy` describe whistle types. They cannot identify the named animals as emitters during these recordings. See H28 for the effect on next-label prediction.
