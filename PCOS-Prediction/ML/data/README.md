# Where the data comes from

## `PCOS_data.csv`: hospital patients in Kerala, India

541 women from 10 hospitals, 177 of them with PCOS. Shared on Kaggle by Prasoon Kottarathil: https://www.kaggle.com/datasets/prasoonkottarathil/polycystic-ovary-syndrome-pcos. Check the licence on that page before reusing it.

## `pakistan_students.csv`: university students in Pakistan

638 women aged 18 to 26, from an online survey. Taken from the raw data published with:

> Rizvi M, Islam MA, Aftab MT, Naqvi AA, Jahangir A, Ishaqui AA, Iqbal MZ, Iqbal MS (2023). Knowledge, attitude, and perceptions about polycystic ovarian syndrome, and its determinants among Pakistani undergraduate students. PLOS ONE. https://doi.org/10.1371/journal.pone.0285284

Raw data: https://plos.figshare.com/articles/dataset/SPSS_raw_data_/23195376, licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Changes made here: kept 7 of the 139 columns, replaced codes with their labels, and removed 8 repeated rows.

- `pcos` is what each student said about herself. It wasn't checked by a doctor, and some students who answered "No" may have PCOS without knowing.
- `hair_score` is the total from nine pictures of body hair growth. The study calls a score above 15 moderate or severe.
