---
id: S01
title: OpenWhistle, a large-scale longitudinal dataset and benchmark of bottlenose dolphin vocalizations
stewards: Faadil Mustun, Chiara Semenzin, Roberto Dessi, Pablo Robin Guerrero, Pierre Orhan, Alexis Emanuelli, Emanuele Rossi, Yair Lakretz, Gonzalo de Polavieja, German Sumbre (recordings at Dolphin Reef, Eilat)
year: 2026
link: https://github.com/sumbre-lab/OpenWhistle · https://huggingface.co/collections/dolphinteam/neurips26-openwhistle-6a2ac4d02f951a035d8329dd · arXiv 2609.34839
version: Classification dataset revision 1026daf811f1f134d98a977e0cdd1e1129692497; detection dataset revision c2e89807b51142e106b76d486f4cf620ec63c1fb (the revisions pinned by the OpenWhistle benchmark)
terms: Datasets, model weights, figures and results CC BY 4.0 (LICENSE-DATA in the OpenWhistle repository); code MIT
access: Open download from Hugging Face
cite: Mustun et al. (2026). OpenWhistle: A Large-Scale Longitudinal Dataset and Benchmark of Bottlenose Dolphin Vocalizations. NeurIPS 2026 Datasets and Evaluations Track. arXiv:2609.34839
---
About 180,000 whistles (114 hours) recorded 2019 to 2024 from a stable pod of five dolphins (Luna, Nana, Nikita, Neo and the visitor Yosefa) in a semi-natural enclosure open to the sea. 8,354 whistles are expert-labeled into 7 signature and 3 non-signature types; the labeled whistles were recorded between 2019-11-13 and 2020-03-12 in 261 sessions, and the later years appear only in the unlabeled Pretraining subset. Benchmark splits are fixed and separate recording sessions. Subsets on the Hub: Pretraining, Classification-Finetuning (configs unbalanced and balanced), Detection-Finetuning (0.5 s windows, 7 labels) and CNN. Raw recordings were 96 kHz.
