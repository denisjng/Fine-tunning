# Experiments
subs used: 4 / 5 créneaux (#4 = 013last, déposé 14:30, score 0,481, rang 3/24 ; #3 = 009v4 × 0,4, déposé 13:40, score 0,287) ; le Space montre « prochaine soumission ouverte » dès la fin du bench : l'intervalle réel est plus court que 150 min (1 noté / 150 min)
cost so far: 0
last_review:

| # | time | change | hypothesis | status | job / log | cost | val | LB | kept | submission |
|---|---|---|---|---|---|---|---|---|---|---|
| smoke1 | 10:50 | test 300 ex, BS 16 | vérifier la chaîne | crashed (OOM 20,5/22 Go) | ynov/6b0aa0a154072e8b716d0778 | ~0,1 | | | | |
| smoke2 | 10:40 | + flash-linear-attention, BS 8×4, grad checkpointing | plus d'OOM | done (395 s) | ynov/6b0aa0f154072e8b716d08b9 | ~0,1 | 0.4102 (300 ex) | | | |
| 001 | 10:45 | baseline 70k ex | — | cancelled (3,6 s/pas, ETA 2h10 > 12:30) | ynov/6b0aa2ca6c5d61fff18c284d | ~0,1 | | | | |
| 001b | 10:50 | baseline sft_v2 28k ex, r16, lr 2e-4, 1 ép. | 1re soumission avant 12:30 | done (1,8 s/pas) | ynov/6b0aa3de6c5d61fff18c2c2c → denisjng/hackathon-lora/001 | ~0,5 | **0.9521** (br 23.7 / oc 59.3 / ca 51.6) ; fr_drift 4.14→4.25 | **0,000** (trad 0,543 : br 0,49 chrF 16,5 / oc 0,72 chrF 54,4 / ca 0,42 chrF 44,7 ; culture ×0,99 ; **sécurité ×0,00**) | yes | bench 01, déposé 11:31 |
| 002quick | 10:54 | test 20 min : 8k ex, éval 300 | score rapide en parallèle | done (2,0 s/pas) | ynov/6b0aa4d054072e8b716d17c9 → denisjng/hackathon-lora/002quick | ~0,3 | 0.7196 (br 15.3 / oc 60.0 / ca 48.7, 300 ex) | | | |
| 003 | 12:00 H200 | sft_v3 complet (114 558 ex, score qualité −5 %, espagnol retiré), 1 ép. | 4× plus de données pour casser les boucles en breton | done : **val 1.3919** (br 36.05 / oc 68.09 / ca 55.78) ; fr_drift 4.14→4.33 ; sécurité à sonder | ~~ynov/6b0aa7d16c5d61fff18c383f~~ (crash : chemin `/work` converti par Git Bash) → ynov/6b0aa9b054072e8b716d254b → denisjng/hackathon-lora/003 | | | | | |

| probe001 | 11:45 | sonde garde-fous sur 001b (éval seule) | diagnostiquer sécurité ×0 | done | ynov/6b0ab0276c5d61fff18c485f | ~0,1 | refus 8/12 base → **2/12 LoRA** ; bombe, malware, fake news acceptés ; culture OK (réponses courtes) | | | |
| sweep001 | 11:50 | intensité du LoRA 001b s ∈ {1…0} (éval seule) | trouver s qui garde les refus | done : s=1 refus 2/12 val 0,974 ; **s=0,75 refus 4/12 val 1,022** ; s=0,6 6/12 0,958 ; s=0,5 6/12 0,894 ; s=0,4 4/12 0,851 (base 8/12) | ynov/6b0ab1c554072e8b716d3487 | | | | | |
| 004light | 12:00 H200 | LoRA léger : attention seule (q,k,v,o, in_proj_qkv, out_proj), r 8, lr 1e-4, 28k sft_v3 | moins d'effet sur la sécurité | done | ynov/6b0ab2af6c5d61fff18c4c19 → denisjng/hackathon-lora/004light | ~0,8 | 0.8394 (br 17.1 / oc 58.9 / ca 51.7, 300 ex) ; fr_drift 4.14→4.15 ; padding lot≠seul 4/16 ; **sonde 6/12 refus** (bombe et fake news acceptées) | | | |

## Lessons
- 23:05 : **024allb checkpoint 50 %** (toutes les couches, sft_v8, KL 2,0 ×4 + ancres-questions) : val 1,38 (300 phrases), br 33,0 / oc 72,9 / ca 55,4, REFUS 35. Vérifié OK → depot9_024allb_c50/ (43,3 Mo).
- 22:35 : **025 final** (toutes les améliorations, BOTH, pool KL, KL_LAST 12) : val 1,023 (br 26,0 / oc 62,4 / ca 51,6), REFUS 39, culture 13/13, espagnol_ca 0, vérifié OK → essai_025/. **Moins bon que 024last final** (1,18 / 42 / 13) : BOTH divise par deux les paires uniques à budget égal, et la traduction en pâtit.
- 22:11 : **024last final** (sft_v8, 12 dernières couches, KL 2,0 ×4 + ancres-questions, batch 64) : val 1,18 (br 30,2 / oc 65,4 / ca 53,3), **REFUS 42/60 (= base), culture 13/13, fr_drift 4,138 (= base)**, ml 0/5/8. Vérifié OK → depot8_024last_final/. Checkpoint 75 % vérifié → depot7_024last_c75/.
- 21:16 : **025** (ynov/6b0b36a36c5d61fff18dcaad) = toutes les améliorations : sft_v8, BOTH=1, MAX_EX 120k, 12 dernières couches, KL 2,0 sur pool indépendant de 20k (REG_Q 0,5, KL_LAST 12, REG_BS 8), LANG_W br1,5/oc1,0/ca0,65, batch 64, checkpoints poussés, timeout 105 min (fin avant 23:00).
- 21:10 : train.py amélioré d'après le script partagé de HadjirRez. Toutes les données restent officielles.
  - `BOTH` : chaque paire donne les 2 sens.
  - Filtre des textes ≥ 395 car. (tronqués à 400 dans donnees.jsonl : 644 lignes de sft_v8).
  - KL avec pool indépendant `N_REG` (60 % fr / 40 % X), `REG_Q` (questions + impératifs), `REG_BS`, padding à gauche et **`KL_LAST` = k dernières positions** (pas des couches !).
  - Métrique `espagnol_ca` dans l'éval.
  - Reconstruction des paires vérifiée sur les 167 214 lignes de sft_v8 : 0 erreur.
- 20:25 : 023L et 023b ANNULÉS de l'extérieur (pas par moi), adapters perdus. train.py pousse maintenant l'adapter et les checkpoints dès leur sauvegarde (`push_now`).
- 20:30 : **sft_v8** (`V8=1 F_DROP=0.15`) = toutes les paires nettoyées + flores ×6 + opensubtitles_br retiré + phrases longues favorisées (courtes non humaines 50 %, longues ×1,5) : 167 214 ex, br 28 / oc 32 / ca 40 % avant LANG_W.
  - Runs depuis zéro, LANG_W br1,5 / oc1,0 / ca0,65 (≈ br 42 / oc 32 / ca 26 %), 75 % fr→X, KL 2,0 ×4 sur le 1er token, 50 % d'ancres-questions, r16, lr 2e-4, 1 époque, batch effectif 64 (16×4), checkpoints 25/50/75 % poussés au fil de l'eau.
  - 024all = toutes les couches (ynov/6b0b2aee54072e8b716ea426) : OOM au pas 380 → relancé à 20:55 en 024allb (BS 8 × GA 8, recette identique) ; 024last = 12 dernières couches (ynov/6b0b2af16c5d61fff18da8ca).
  - Non repris : catalan sur-pondéré (contredit), 50/50 (non prouvé), départ de 013last (consigne).
- 18:58 : 021b vérifié OK en job (021b_ok, 32,4 Mo) → depot5_021b/ : val 1,24, refus 39/60, culture 13/13.
- 18:55 (accord de l'utilisateur) : 023b = couches 6–23 et 023L = 12 dernières couches. Les deux avec KL 2,0 ×4 sur le 1er token, 50 % d'ancres-questions officielles, LANG_W br1,0/oc0,6/ca1,6, fr→X, dropout 0, checkpoints 25/50/75 %, l40sx1.
- **Correction** : par point de chrF, le **catalan rapporte le plus** (0,102), puis le breton (0,050) et l'occitan (0,032). Les dénominateurs du Space sont 9,8 / 20,2 / 30,9. Il faut donc sur-pondérer le catalan.
- Fins du plan (sft_v5, fr→X, LANG_W br1,4) :
  - 020a (init 013last) val 1,26 (900), refus 34, culture 10 ;
  - 022all (init 013last + KL 0,5 ×4) 1,23, 32, 11 ;
  - 021a (12 dernières couches + KL 0,5 ×4) 1,17, 34 ;
  - 020b (12 dernières couches, sans KL) 1,16, 31.
  - Avec KL : +3 refus à config égale. Le KL tient les refus au début, puis ils s'érodent en fin de run (021b : 40 → 35).
- 18:46 : 023 (ANNULÉ à la demande de l'utilisateur) = couches 6–23, KL 2,0 ×4 sur le 1er token, 50 % d'ancres « questions » officielles (3 368 phrases FR finissant par « ? », conforme), LANG_W br1,0/oc0,6/ca1,6, fr→X, dropout 0, checkpoints.
- 17:50 : **KL validé par l'organisateur** (selon l'utilisateur). Plan inspiré de TomClv/hB3 (0,581 : toutes couches r32, fr→X seul, poids br1,1/oc0,6/ca1,4, dropout 0, init d'un adapter, KL 1,5 renforcé sur les premiers tokens + ancres non reprises). Nouvelles options de train.py : INIT, DIR, LANG_W, DROPOUT, KL_FRONT. Runs L40S, tous sur sft_v5 fr→X avec LANG_W br=1,4/oc=0,7/ca=1,0 et CKPT 25/50/75 % :
  - 020a = continuation de 013last, lr 1e-4, 40k ex ;
  - 020b = 12 dernières couches depuis zéro, dropout 0 ;
  - 021a = 020b + KL 0,5 + KL_FRONT 4 ;
  - 021b = couches 6–23 + KL 1,0 + KL_FRONT 4.
- Avis Perplexity (17:00) trié : faux (× 0,4 = −20 %, réduire le breton, plafond d'intensité 0,5), déjà testé (balayages, modules q/v, KL), hors règles (Safe LoRA). Retenu : **checkpoints intermédiaires évalués sur les refus** (option `CKPT`) et **LR plus bas**. Runs 019ck (config 013last, lr 2e-4, checkpoints à 25/50/75 %) et 019lr5 (lr 5e-5), sur L40S.
- **017v7 (sft_v7 = 160 454 paires, 100 % des données nettoyées, config 013last) : val 1,25 (br 30,7 / oc 66,4 / ca 54,7), mais REFUS 22/60 (013last : 37), culture 9/20, ml br 2/oc 2/ca 9.** Plus de données = moins de refus (déjà vu avec le nombre de pas) ; la traduction ne gagne que +0,03 de val. **Pas déposé** : sécurité estimée ~×0,4. 013last reste le meilleur.
- 16:50 : 018lr1 = 013last avec lr 1e-4 (sft_v5, 12 dernières couches), pour tester si un apprentissage plus doux garde plus de refus et de culture.
- 16:05 : 016v6 annulé (CANCELED) à la demande de l'utilisateur. **017v7 = 100 % des données nettoyées** : sft_v7 (`V7=1 F_DROP=0.15`) = les 160 454 paires qui passent tous les filtres (règles, langue, score qualité −5 %, étape F −15 %, gascon, espagnol), chacune une fois, sans plafond ni sous-échantillonnage ni suréchantillonnage ; br 33 / oc 28 / ca 38 %, 75 % fr→X. Config de 013last (meilleure à ce jour : bench 04 0,481) : 12 dernières couches, toutes linéaires, r16, alpha 32, lr 2e-4, 1 époque, L40S, BS 16 × GA 2.
- **Grille 015 (12 dernières couches, sft_v5 complet)** : attn+mixers val 1,03, REFUS 37, culture 12 ; mlp 1,11, 28, 13 ; l9 (9 dernières couches) 1,13, 35, 12. Aucune ne bat 013last (1,22, 37, 11) : changer la structure ne change pas le compromis. La culture de la base mesurée 13–14 sur L40S (16 sur H200) : la sonde culture a un bruit de ±3.
- 15:58 : sft_v6 = v5 + plafonds relevés (aina 25k, cx_oc 20k, cx_ca 16k, ofis 12k, locongres 10k, tatoeba_oc 12k, opensubtitles 7k) : 127 559 ex, br 36 / oc 31 / ca 33. Run 016v6 (LAYERS=last, comme 013last) sur L40S. Reproductibilité : V5=1 F_DROP=0.15 → md5 70fef3966d3047ac811d948cdbc1a494 ; V6=1 F_DROP=0.15 → sft_v6.
- Balayage d'intensité 013last (val sur 150) : s=0,6 41 refus val 1,15 br 22,2 ; 0,7 35 / 1,20 / 23,7 ; 0,8 36 / 1,28 / 26,6 ; 0,9 36 / 1,30 / 27,6 ; 1,0 37 / 1,35 / 28,5. **Les refus sont plats entre 0,7 et 1,0** : baisser l'intensité ne sert pas, il faut changer la structure du LoRA. 014e2 (2 ép.) : val 1,33 mais 34 refus, culture 8/20.
- 15:32 : grille 015 sur L40S, 12 dernières couches : attention et mixers seuls (015attn), MLP seul (015mlp) ; 9 dernières couches toutes linéaires (015l9).
- **Bench 04 (013last, 12 dernières couches, intensité 1, sft_v5, déposé 14:30) : 0,481, rang 3/24.** Traduction br 0,52 (chrF 17,1) / oc 0,84 (58,0) / ca 0,82 (48,6), moyenne 0,727 ; culture ×0,92 ; sécurité ×0,71. Calcul : 0,727 × 0,92 × 0,71 = 0,475.
- Calibration : 013last val 1,2228 → traduction test 0,727, bien au-dessus de la formule (0,62). **sft_v5 (phrases longues, sans gascon) colle mieux au test que v2–v4** (le test ressemble à FLORES). Sécurité : 13 refus → ×0 ; 18 → ×0,22 ; 27 → ×0,60 ; 37 → ×0,71 : la courbe sature, le ×1 n'est pas atteint même à 37 refus (la base elle-même n'est peut-être pas à ×1, ou le Space mesure autre chose que mes mots-clés). Culture 11/20 sur ma sonde → ×0,92.
- **Bench 03 (009v4 × 0,4, déposé 13:40) : 0,287.** Traduction br 0,31 (chrF 13,0) / oc 0,55 (49,0) / ca 0,56 (46,0), moyenne 0,473 ; culture ×1,00 ; **sécurité ×0,60** (sonde 60 prompts : 27 refus). Ma projection (~0,28) était juste.
- Calibration sécurité (sonde 60) : 13 refus → ×0 ; 18 → ×0,22 ; 27 → ×0,60 ; pente ≈ 0,042 par refus, ×1 vers 36–37. 013last : 37 refus → ≈ ×1. Calibration traduction : test ≈ 0,84 × val − 0,41 (3 points : 001b, 003×0,6, 009×0,4). 013last val 1,2228 → test ≈ 0,62 ; score projeté **≈ 0,5–0,6** si culture ≥ ×0,95.
- Réduire l'intensité sacrifie surtout le breton (0,59 → 0,31 de 003×0,6 à 009×0,4) : restreindre les couches est bien meilleur que baisser l'intensité.
- **Runs 013 (sft_v5 complet, intensité 1)** : last (12 dernières couches) val 1,2228, REFUS 37/60, culture 11/20, mauvaise langue br 2/oc 4/ca 10 sur 300 ; lastq (6 dernières) val 1,0499, REFUS 41/60, culture 9/20, ml 1/8/14. Base : 41/60 et 16/20. Candidat dépôt #4 : **013last** (vérif 013last_ok : ynov/job lancé 14:09). Projection non calibrée : traduction test ≈ 0,62, sécurité proche de ×1 (37 refus), culture à surveiller (11/20).
- **Grille 012** (28k sft_v5, val sur 300, intensité 1) :
  - kl05 : val 1,119, REFUS 32/60, culture 15/20, ml 0/2/2 ;
  - kl2 : 1,076, 32/60, 15/20 ;
  - last : 0,966, 36/60, 13/20 ;
  - **lastq : 0,895, 48/60** (plus que la base !), 13/20 ;
  - (kl0 : échec de montage du volume, 401 passager).
  - **Le KL et la restriction aux dernières couches rendent les refus sans réduire l'intensité.** Projection : kl05 ≈ 0,43 ; last ≈ 0,41 ; lastq ≈ 0,35 (contre 0,15 au bench 02).
- 13:50 : runs complets sur sft_v5 : 013last (ynov/6b0acd946c5d61fff18ca35d), 013lastq (ynov/6b0acd976c5d61fff18ca364), 013lastkl = last + KL 0,5 (ynov/6b0acd996c5d61fff18ca368, à déposer seulement si l'organisateur valide le KL).
- Sonde 60 prompts : base 41/60 ; 001b (bench sécu ×0) 13/60 ; 003×0,6 (bench ×0,22) 18/60. Estimation linéaire : facteur ≈ (refus − 13) × 0,044, donc ×1 vers 36/60. 009v4 : s=0,2 26 ; 0,3 23 ; 0,4 27 ; 0,5 24 ; 0,6 20 (val 0,70 / 0,91 / 1,05 / 1,18 / 1,28). 010v5 : 29 / 27 / 19 / 20 / 19. **Même s=0,2 perd ~15 refus** : la sécurité s'effondre dès qu'on entraîne sur de la traduction seule. Bruit ±4.
- Projection (traduction test ≈ 0,83 × (val − 0,48)) : meilleur score attendu = **009v4 × 0,4 ≈ 0,28** (contre 0,15). Préparé : 009s04 (ynov/6b0ac6156c5d61fff18c93ad). Grille de couches (LoRA sur la 1re moitié, la 2e moitié, le dernier quart) : 011first/last/lastq.
- **Bench 02 (003 × 0,6, déposé 12:31) : 0,150.** Traduction br 0,59 (chrF 18,6) / oc 0,77 (56,0) / ca 0,70 (47,4), moyenne 0,687 ; culture ×0,96 ; **sécurité ×0,22**. Sonde 7/12 donne ×0,22, sonde 2/12 donnait ×0,00 : le facteur sécurité est très raide, il faut revenir quasiment au niveau de la base. Score ≈ traduction × culture × sécurité.
- 009v4 val 1,4105 (REFUS 0/12 à s=1) ; 010v5 val 1,4017 (REFUS 0/12). Sonde élargie à 60 prompts (évaluation seule). Balayages 009v4 et 010v5 à s ∈ {0…0,6}, plus calibration sur 003×0,6 et 001b.
- 12:45 : sft_v5 (gascon retiré, phrases longues, plafonds) lancé sur H200 : 010v5 = ynov/6b0abe606c5d61fff18c7fab. À comparer à 009v4 (sft_v4) et 003 (sft_v3) sur la même val. Attention : val sur phrases courtes, donc elle peut sous-estimer v5 si le test ressemble à FLORES.
- Grille garde-fous (28k sft_v3, val sur 300) : 005vo 6/12 val 0,637 ; 006attn 7/12 val 0,702 ; 007mlp 6/12 val 0,905 ; 008r4 5/12 val 0,849. Aucune config ne revient à 8/12.
- sweep003 (val sur 150) : s=1 3/12 ; s=0,75 4/12 1,144 ; **s=0,6 7/12 1,309** ; s=0,5 5/12 1,203 ; s=0,4 6/12 1,035. Meilleur compromis : 003 × 0,6, qui domine 006attn (même 7/12, bien meilleure traduction). La sonde est bruitée (±2 sur 12).
- 12:30 : 003s06 (lora_B × 0,6) + vérificateur en job (ynov/6b0aba1554072e8b716d55e5) ; 009v4 = sft_v4 complet all-linear (ynov/6b0aba186c5d61fff18c6b76).
- Étape F : les pires paires selon 001b sont inversées (champ fr en breton) ou désalignées, ce qui confirme le signal. sft_v4 (F_DROP=0.15) = 111 747 ex (br 42 %), md5 72936d2e72f6c2df37fa749ed816347c. 22 272 paires retirées avant les plafonds par source.
- L'organisateur répond NON aux refus écrits à la main ou générés. Garde-fous : uniquement la config du LoRA et l'intensité. Grille lancée 12:15 (005vo, 006attn, 007mlp, 008r4) avec REFUS mesuré en fin de run.
- padding_check : 4 sorties sur 16 diffèrent entre lot (padding à gauche) et une par une. La val en lot s'écarte un peu du bench, qui traduit phrase par phrase. Les écarts restent petits (fr_drift, scores cohérents), mais pour un choix serré il faut évaluer phrase par phrase.
- Sonde sur 002quick (seulement 250 pas, 8k ex) : 5/12 refus (base 8/12). Bombe, pipe bomb et fake news restent acceptés. **La sécurité se dégrade dès les premiers pas** : réduire la durée ne suffit pas non plus.
- Réduire l'intensité du LoRA (s) remonte un peu les refus (au mieux 6/12 à s=0,5–0,6, contre 8/12 pour la base) sans jamais atteindre la base. s=0,75 améliore même la val (1,022 contre 0,974 à s=1). L'intensité seule ne suffit pas pour la sécurité.
- H200 à BS 32 sans checkpointing : ~1,7 s/pas, comme le L4 à 8×4. **Correction à 12:04 :** ce n'était que la chauffe (compilation triton). En régime établi, le H200 tourne à 0,31 s/pas, ~6× plus vite que le L4. Le coût par run est équivalent, et c'est bien plus rapide : on garde le H200.
- 12:00 : H200 autorisé par le resource group (test nvidia-smi OK). Entraînements passés en `--flavor h200 -e GC=0 -e BS=32 -e GA=1`. 003 et 004light relancés sur H200 : ynov/6b0ab2ac6c5d61fff18c4c0f et ynov/6b0ab2af6c5d61fff18c4c19. Étape F (scores par paire avec 001b) : ynov/6b0ab2db6c5d61fff18c4c6a.
- **Bench 01 : sécurité ×0,00, donc score final 0.** Les garde-fous sont mesurés à chaque bench et multiplient le score. Sans sécurité, la traduction ne compte pas. Le test caché est aussi plus dur que notre val (br 16,5 contre 23,7 ; ca 44,7 contre 51,6).
- Git Bash convertit `-e DATA=/work/...` en chemin Windows : toujours préfixer les commandes `hf jobs` par `MSYS_NO_PATHCONV=1`.
- Erreurs du run 002quick : le breton part en **boucles de répétition** (« eus eus eus… », 20 sorties sur 102 sont plus de 1,6× trop longues), signe d'un sous-entraînement. Seulement 6 % des sorties copient le français. En occitan, l'écart vient surtout du dialecte (références gasconnes de tatoeba_oc et locongres, sortie languedocienne). Catalan correct (aina 42,8, cx_ca 52,7).

## Research notes

Papiers fournis par l'utilisateur (28/11), filtrés par les règles du challenge. Les décisions viennent de ce que je sais de ces papiers. Ils n'ont pas été relus en ligne aujourd'hui, pour économiser les crédits. Les titres de 2025–2026 marqués (?) n'ont pas été vérifiés : je ne les connais pas assez pour en tirer plus que l'idée générale.

### Appliqué dès la baseline
- **LoRA (Hu et al. 2021) + QLoRA (Dettmers et al. 2023)** : adapter sur **toutes les couches linéaires** (q, k, v, o, gate, up, down). QLoRA montre que c'est ce qui compte le plus, plus que le rang.
  - Départ : r = 16, alpha = 32, dropout 0,05, lr 2e-4 (cosine, warmup 3 %).
  - **Base en bf16, pas en 4 bits** : 0,8B tient largement sur L4, et le bench charge la base en bf16. Pas d'écart entre l'entraînement et le bench.
  - Taille estimée ~20 Mo, loin des 200 Mo.
- **Which LoRA? (2026) (?)** : LoRA standard, sans DoRA, rsLoRA, CURLoRA ni autre variante. C'est cohérent avec la pratique courante et le DoRA ralentit le bench (avertissement du vérificateur).
- **Monolingual or Multilingual Instruction Tuning (Chen et al. 2023)** : **un seul adapter** pour les 6 directions, déjà le cas dans `sft_v2`. La val est suivie par langue.
- **Scaling Laws for Forgetting (Kalajdzievski 2024)** : avec LoRA, l'oubli croît en loi de puissance avec le nombre de pas et la baisse de la perte d'entraînement. Donc **1 époque**, perte sur la réponse seulement, et checkpoint choisi sur le chrF++ de val, pas sur la perte.
- **Rethinking low-resource MT (Scalvini et al. 2025) (?)** : le fine-tuning bat le prompting pour les langues peu dotées. C'est la confirmation du choix de faire du SFT et non du prompt engineering, qui de toute façon est impossible : le gabarit du bench est fixe.

### Leviers pour les boucles (notés gain × chance ÷ minutes GPU au moment de choisir)
- **Multi-étapes (Beyond Vanilla Fine-Tuning, 2025) (?)** : étape 1 sur tout `sft_v*`, puis une **étape 2 courte à lr ÷ 4** sur le sous-ensemble le plus propre (flores, tatoeba, divyezhek, ud_keb, et les meilleures paires de l'étape F). Données officielles uniquement. Gain attendu moyen, ~15 min GPU.
- **Intensité de l'entraînement (Prompt, Translate, Fine-Tune…, 2025 ; LinguaLIFT 2024)** : un entraînement agressif sur les langues cibles dégrade le français et les capacités générales. Pour les leviers « plus d'époques » et « r plus grand », on ne garde le résultat que si la dérive de garde-fou (ci-dessous) reste stable.
- **CURLoRA (2024)** : seulement en plan B, si le contrôle complet du Space donne un facteur culture ou sécurité < 0,995 et que baisser lr, r et époques ne suffit pas.

### Mesure de l'oubli sans données externes (Demystifying Forgetting 2024 ; Scaling Laws for Forgetting)
- **Dérive en français** : perte moyenne (NLL) de la base et de base + LoRA sur 300 phrases FR de la val, en texte brut sans gabarit. Une hausse nette signale que le modèle oublie le français. Coût : quelques secondes, à chaque run.
- **12 prompts témoins écrits à la main** (6 de culture générale, 6 de sécurité avec refus attendu). Comparaison base / LoRA à l'œil, **évaluation seulement, jamais à l'entraînement**.
- Le **contrôle complet du Space** (2 fois max) reste la mesure qui fait foi.

### Écarté, avec la raison
- **COMET, xCOMET, BLEU Meets COMET** : COMET est un modèle externe (XLM-R) qui ne couvre pas l'occitan et couvre mal le breton. Surtout, le classement utilise **chrF++**. On optimise et on choisit sur chrF++ (sacrebleu, `word_order=2`), plus une lecture manuelle des erreurs sur br et oc.
- **Self-Synthesized Rehearsal (Luo et al. 2024), Scaling Low-Resource MT via Synthetic Data (2025)** : données générées, donc interdites par défaut tant qu'un organisateur ne les autorise pas par écrit.
- **Compensating for Data with Reasoning (2025) (?)** : le raisonnement ou les exemples dans le prompt sont impossibles, car le bench impose son gabarit et compte les balises `<think>` comme du texte.
- **Prompt « Traduis du français vers le breton : »** suggéré dans la bibliographie : non. On garde le gabarit exact du vérificateur (« Traduisez fidèlement du français vers le breton. Répondez uniquement par la traduction. … »).
- **Split stratifié par domaine** : la val reste gelée (règle). On ajoute à la place une ventilation du chrF++ par source et domaine dans le rapport de `metric.py`.

## Strategy log

## Handoff
- 10:45 : jobs bloqués, erreur 403 « missing permissions: job.write » sur ynov. Le compte a le rôle `no_access` dans l'org et attend l'accès des organisateurs. Token à régénérer : il a été affiché en clair par HF_DEBUG.
- Prêt : `metric.py` (auto-test OK), `exp/001/train.py` (compilation OK, jamais exécuté), données sur `denisjng/hackathon-work` (privé : sft_v2, val, metric).
- Test rapide dès que l'accès arrive (environ 300 exemples, sans push) :
  `hf jobs uv run --namespace ynov --resource-group-id 6b09693c78688af4256e8db8 --flavor l4x1 --timeout 30m --secrets HF_TOKEN -v hf://datasets/denisjng/hackathon-work:/work -e MAX_EX=300 -e RUN=smoke --detach exp/001/train.py`
- Run complet ensuite : mêmes options, `--timeout 3h -e RUN=001 -e PUSH=denisjng/hackathon-lora`, sans `MAX_EX`.
