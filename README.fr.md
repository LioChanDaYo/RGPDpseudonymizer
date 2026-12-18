> 🇬🇧 [English](README.md) | 🇫🇷 **Français**

# GDPR Pseudonymizer

[![Version PyPI](https://img.shields.io/pypi/v/gdpr-pseudonymizer)](https://pypi.org/project/gdpr-pseudonymizer/)
[![Versions Python](https://img.shields.io/pypi/pyversions/gdpr-pseudonymizer)](https://pypi.org/project/gdpr-pseudonymizer/)
[![Licence : MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/LioChanDaYo/RGPDpseudonymizer/actions/workflows/ci.yaml/badge.svg)](https://github.com/LioChanDaYo/RGPDpseudonymizer/actions/workflows/ci.yaml)
[![Documentation](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://liochandayo.github.io/RGPDpseudonymizer/)

**Pseudonymisez vos documents français grâce à l'IA, avec relecture humaine obligatoire**

Préparez vos documents sensibles pour l'analyse par IA en toute sérénité : traitement entièrement local, relecture humaine systématique, conformité RGPD.

---

## Nouveautés de la v2.3

- **Les noms ajoutés sont remplacés partout** — Un nom ajouté à la main (`[A]` en ligne de commande, « Ajouter comme entité » dans l'application) est désormais remplacé à chaque endroit où il apparaît, y compris écrit en majuscules ou en majuscules sans accents (« ZORBAL », « HELENE »), jamais dans un mot écrit en minuscules (« Petit » laisse « petit »). Un nom de deux mots ou plus est trouvé quels que soient ses accents et ses majuscules.
- **Les corrections couvrent tout le nom** — Corriger un nom ou changer son type s'applique désormais à chaque endroit, dans l'application comme en ligne de commande, dans les cellules Excel et CSV aussi, et avec le nom complet que vous saisissez : corriger « Élorine » en « Élorine du Prélis » ne laisse plus « du Prélis » en clair.
- **Votre propre pseudonyme est utilisé** — Le pseudonyme que vous choisissez (« Changer le pseudonyme », `[C]`) est désormais écrit dans le fichier et conservé pour les documents suivants. Avant, un pseudonyme généré était utilisé à sa place.
- **Un effacement complet** — `delete-mapping "Nom"` supprime tous les pseudonymes enregistrés de ce nom : chaque type, et chaque façon dont il a été écrit en majuscules ou avec ses accents. Le journal d'effacement ne garde plus le nom effacé, et les noms que les versions précédentes y avaient écrits sont retirés la première fois que la v2.3 ouvre la base.
- **Des lots plus sûrs** — Dans la validation par lot de l'application, chaque document garde ses propres décisions et son résultat quand vous passez d'un document à l'autre, et un lot en cours ne peut plus se mélanger à un autre traitement. Quand plusieurs documents d'un `batch` rencontrent le même nouveau nom au même moment, il reçoit un seul pseudonyme.
- **Aucun nom laissé en clair sans prévenir** — Les noms que vous n'avez ni acceptés ni rejetés sont annoncés avant l'écriture du fichier. Quand le détecteur ne trouve aucun nouveau nom, la ligne de commande demande s'il faut en ajouter un qu'il a manqué.
- **Même nom, deux types** — « Zorbaville » la ville et « Zorbaville » l'entreprise reçoivent désormais des pseudonymes distincts. Votre base de correspondances est convertie une fois, la première fois que la v2.3 l'ouvre ; ensuite, ne l'ouvrez plus avec la v2.2 ou une version antérieure (copiez-la d'abord si vous risquez de revenir en arrière).
- **Une détection plus précise** — Un seul candidat par nom au lieu de fragments ; les intitulés de poste (CTO, DRH, « VP Europe ») ne sont plus proposés comme organisations ; les noms ne débordent plus sur la ligne suivante ; moins de faux lieux ; les noms à particule (« van der », « Le ») restent entiers ; les personnes saluées, les organisations suivies de leur pays, les sigles et les alias définis dans un contrat sont désormais proposés ; les accents stockés comme un signe séparé sont pris en charge. Sur un examen final à l'aveugle de 30 documents inédits, la détection obtient un F1 de 61,4 % (voir [Précision de la détection](#précision-de-la-détection-epic-10-octobre-2026)).

<details>
<summary>Points forts de la v2.2</summary>

- **Choix du modèle spaCy** — `--model` / `pseudonymization.model` acceptent n'importe quel nom de paquet spaCy (p. ex. `en_core_web_trf` pour l'anglais) ; `spacy` sélectionne toujours le modèle français `fr_core_news_lg`. Le modèle ne concerne que la détection NLP : expressions régulières, dictionnaires et bibliothèques de pseudonymes restent français. Voir la [référence CLI](docs/CLI-REFERENCE.fr.md).
- **Changer le type d'une entité pendant la validation CLI (`[T]`)** — Passer une entité détectée de PERSON à LOCATION ou ORG (et inversement) pour toutes ses occurrences, au lieu de la rejeter puis la rajouter
- **Délimitation des entités plus propre** — Modifier avec `[E]` n'efface plus le texte voisin ; le motif « Nom, Prénom » exige désormais un prénom connu ; horodatages et ponctuation parasites sont retirés des bords des entités NER ; les noms à lettres non françaises (« María », « Yılmaz ») et les noms composés après un titre sont détectés en entier
- **Installation `pip` corrigée** — la v2.1.3 plantait au démarrage quand pip installait SQLAlchemy 2.1 ; SQLAlchemy est désormais limité à < 2.1
- **Le journal d'audit enregistre le modèle réel** — p. ex. `fr_core_news_lg-3.8.0` au lieu de `spacy-unknown`

</details>

<details>
<summary>Points forts de la v2.1</summary>

- **Validation unique par entité** — Accepter ou rejeter une occurrence s'applique automatiquement à toutes les occurrences identiques dans le document (gain de productivité pour les noms répétés)
- **Support Excel/CSV** — Traitement des fichiers `.xlsx` et `.csv` avec pseudonymisation cellule par cellule pour les cas d'usage RH/conformité (`pip install gdpr-pseudonymizer[excel]`)
> Attention : les tableurs (.xlsx, .csv) ne seront plus acceptés à partir de la version 3.0. Un nom seul dans une cellule peut rester en clair : vérifiez à la main chaque fichier produit.
- **Thème Neutral ID** — Identifiants séquentiels (PERSON-001, LIEU-001, ORG-001) pour les contextes formels/juridiques (`--theme neutral_id`)
- **Amélioration de la précision NER** — Enrichissement des expressions régulières ORG, désambiguïsation POS pour le dictionnaire géographique ; taux de faux négatifs LOCATION réduit de 27 % à 13 %
- **Découvrabilité de l'interface** — Dialogue d'aide F1 avec tous les groupes de raccourcis, persistance du chemin de base de données entre sessions, bouton « Masquer les validées »

</details>

<!-- TODO: Ajouter une capture d'écran de l'interface graphique -->

**Mise à jour :** `pip install --upgrade gdpr-pseudonymizer[gui,excel]`

---

## Téléchargement — Exécutables autonomes (sans Python)

Des exécutables autonomes pré-compilés sont disponibles pour Windows, macOS et Linux. Aucune installation de Python requise.

**[Télécharger la dernière version](https://github.com/LioChanDaYo/RGPDpseudonymizer/releases/latest)**

| Plateforme | Fichier | Notes |
|------------|---------|-------|
| **Windows** | `gdpr-pseudonymizer-2.3.2-windows-setup.exe` | Lancer l'installeur. Ajoute un raccourci au menu Démarrer. |
| **macOS (Apple Silicon)** | `gdpr-pseudonymizer-2.3.2-macos-arm64.dmg` | Ouvrir le DMG, glisser vers Applications. |
| **Linux** | `gdpr-pseudonymizer-2.3.2-linux.AppImage` | `chmod +x` puis exécuter. |

> **Macs Intel :** aucun DMG n'est publié. GitHub a retiré ses runners macOS Intel, et un
> runner Apple Silicon ne peut pas compiler un bundle x86_64 fonctionnel. Installez plutôt
> avec `pip install gdpr-pseudonymizer` — la CLI et l'interface graphique fonctionnent sur Intel.


### Notes par plateforme

- **Windows :** Si SmartScreen affiche « Windows a protégé votre PC », cliquez sur « Informations complémentaires » puis « Exécuter quand même ». Cela apparaît car l'exécutable n'est pas encore signé numériquement.
- **macOS :** Si Gatekeeper bloque l'application, faites un clic droit sur l'app et sélectionnez « Ouvrir ».
- **Linux :** Rendre le fichier exécutable : `chmod +x gdpr-pseudonymizer-*.AppImage`. Si le lancement échoue, installer les dépendances Qt : `sudo apt-get install libegl1 libxkbcommon0`.

### Dépannage (exécutables autonomes)

- **Faux positifs antivirus (Windows) :** Windows Defender ou Norton peuvent signaler les applications compilées avec PyInstaller. Il s'agit d'un faux positif connu.
- **Avertissements Gatekeeper (macOS) :** Faites un clic droit et « Ouvrir » pour contourner l'avertissement.
- **Premier lancement lent :** Le premier lancement peut prendre ~10-15s pendant que le système met en cache les fichiers. Les lancements suivants seront plus rapides.
- **Bibliothèques système manquantes (Linux) :** `sudo apt-get install -y libegl1 libxkbcommon0`

---

## 🎯 Présentation

GDPR Pseudonymizer est un **outil CLI et GUI conçu pour la confidentialité**. Il associe la rapidité de l'IA à la rigueur de la relecture humaine pour pseudonymiser des documents en français. Disponible en **ligne de commande (CLI)** et en **application de bureau**, avec des **exécutables autonomes** pour les utilisateurs n'ayant pas Python installé. Contrairement aux solutions entièrement automatiques ou aux services cloud, il mise sur l'**absence totale de faux négatifs** et sur la **solidité juridique** grâce à un processus de validation obligatoire.

**Pour qui ?**
- 🏛️ **Organisations sensibles à la protection des données** ayant besoin d'analyses IA conformes au RGPD
- 🎓 **Chercheurs universitaires** soumis aux exigences des comités d'éthique
- ⚖️ **Équipes juridiques et RH** qui ont besoin d'une pseudonymisation opposable
- 🤖 **Utilisateurs de LLM** souhaitant exploiter des documents confidentiels en toute sécurité

---

## ✨ Fonctionnalités principales

### 🔒 **Confidentialité au cœur de l'architecture**
- ✅ **Traitement 100 % local** — Vos données ne quittent jamais votre machine
- ✅ **Aucune dépendance cloud** — Fonctionne entièrement hors ligne après installation
- ✅ **Tables de correspondance chiffrées** — Chiffrement AES-256-SIV, dérivation de clé PBKDF2 (210 000 itérations), pseudonymisation réversible protégée par mot de passe
- ✅ **Aucune télémétrie** — Ni collecte analytique, ni rapport d'erreur, ni communication externe

### 🤝 **IA + relecture humaine**
- ✅ **Détection hybride** — NLP + expressions régulières + dictionnaire géographique : F1 de 61,4 % sur 30 documents inédits (exécution CI 38382553368). L'améliorer est une priorité
- ✅ **Validation obligatoire** — Vous vérifiez et confirmez chaque entité (précision finale de 100 %)
- ✅ **Interface de validation rapide** — Interface CLI enrichie avec raccourcis clavier, moins de 2 min par document
- ✅ **Parcours intelligent** — Regroupement des entités par type (PERSON → ORG → LOCATION) avec affichage du contexte
- ✅ **Regroupement des variantes** — Les formes apparentées (« Marie Dubois », « Pr. Dubois », « Dubois ») sont fusionnées en un seul élément à valider, avec mention « Apparaît aussi sous : »
- ✅ **Actions groupées** — Confirmation ou rejet de plusieurs entités en une seule opération

### 📊 **Traitement par lot**
- ✅ **Pseudonymes cohérents** — Une même entité reçoit le même pseudonyme sur 10, 50 ou 100+ documents
- ✅ **Résolution par composition** — « Marie Dubois » → « Leia Organa », « Marie » seule → « Leia »
- ✅ **Gestion intelligente des noms** — Suppression des titres (« Dr. Marie Dubois » = « Marie Dubois »), noms composés (« Jean-Pierre » traité comme un tout)
- ✅ **Traitement sélectif** — Option `--entity-types` pour ne traiter que certains types (ex. : `--entity-types PERSON,LOCATION`)
- ✅ **Gain de temps de plus de 50 %** par rapport à la rédaction manuelle, grâce à la détection préalable par l'IA

### 🎭 **Pseudonymes thématiques**
- ✅ **Résultat lisible** — Thèmes Star Wars, Le Seigneur des Anneaux, prénoms français génériques ou identifiants neutres (PER-001, LOC-001)
- ✅ **Utilité préservée** — L'analyse par LLM conserve 85 % de la valeur du document (score validé : 4,27/5,0)
- ✅ **Respect du genre** — Détection automatique du genre des prénoms français à partir d'un dictionnaire de 945 prénoms, avec attribution de pseudonymes correspondants (prénom féminin → pseudonyme féminin, prénom masculin → pseudonyme masculin)
- ✅ **Tous les types d'entités couverts** — Pseudonymes PERSON, LOCATION et ORGANIZATION pour chaque thème

### 🖥️ **Fonctionnalités de l'interface graphique** (v2.0)
- ✅ **Validation visuelle des entités** — Entités colorées par type (cliquer pour accepter/rejeter), annuler/rétablir
- ✅ **Glisser-déposer** — Déposez vos fichiers sur l'écran d'accueil pour lancer le traitement
- ✅ **Traitement par lot avec tableau de bord** — Progression en temps réel, validation par document, contrôles pause/annulation
- ✅ **Thèmes clair/sombre/contraste élevé** — Préférence de thème persistante, conformité WCAG AA
- ✅ **Interface entièrement en français** — Interface FR/EN complète avec changement de langue en temps réel
- ✅ **Utilisation au clavier uniquement** — Accessibilité complète avec navigation au clavier et lecteurs d'écran

<!-- TODO: Ajouter une capture d'écran de la validation -->

---

## 🚀 Prise en main rapide

**Version actuelle :** 🎉 **v2.3.2** (novembre 2026) — La validation des entités affiche le pseudonyme qui est écrit, et l'installeur Windows remplace proprement la version précédente

### Pour commencer

**Pour les utilisateurs non techniques (sans Python) :**
Téléchargez un exécutable autonome depuis la [section Téléchargement](#téléchargement--exécutables-autonomes-sans-python) ci-dessus et lancez-le directement.

**Pour les développeurs (PyPI) :**
```bash
# CLI uniquement
pip install gdpr-pseudonymizer

# CLI + interface graphique
pip install gdpr-pseudonymizer[gui]

# CLI + support Excel/CSV
pip install gdpr-pseudonymizer[excel]

# Tous les formats optionnels (PDF, DOCX, Excel)
pip install gdpr-pseudonymizer[formats]
```

### Ce que la v2.3 offre

- 🖥️ **Interface graphique** — Validation visuelle des entités avec glisser-déposer, tableau de bord de lot et gestion de base de données
- 📦 **Exécutables autonomes** — Installeur Windows .exe, DMG macOS (Apple Silicon), AppImage Linux — Python non requis
- ♿ **Accessibilité WCAG 2.1 AA** — Navigation au clavier, lecteurs d'écran, mode contraste élevé
- 🌐 **Interface française** — Interface GUI FR/EN complète avec changement de langue en temps réel
- 🤖 **Détection assistée par IA** — La détection hybride NLP + regex atteint un F1 de 61,4 % (rappel 60,6 %) sur 30 documents inédits écrits par un autre auteur (exécution CI 38382553368)
- ✅ **Relecture humaine obligatoire** — Vous vérifiez toutes les entités (précision finale 100 %)
- 🔒 **Traitement 100 % local** — Vos données ne quittent jamais votre machine
- 📄 **Support PDF/DOCX** — Traitement direct des fichiers PDF et DOCX (extras optionnels)
- 📊 **Support Excel/CSV** — Traitement des fichiers .xlsx et .csv avec pseudonymisation cellule par cellule (extra optionnel : `[excel]`)
> Attention : les tableurs (.xlsx, .csv) ne seront plus acceptés à partir de la version 3.0. Un nom seul dans une cellule peut rester en clair : vérifiez à la main chaque fichier produit.
- 🆔 **Thème Neutral ID** — Identifiants séquentiels (PERSON-001, LIEU-001) pour les contextes formels/juridiques
- 🎯 **Précision NER** — Taux de faux négatifs LOCATION réduit de 27 % à 13 % via enrichissement regex et désambiguïsation POS
- 🧠 **Choix du modèle spaCy** — Français par défaut ; n'importe quel modèle spaCy pour la détection (p. ex. `--model en_core_web_trf`)
- 🏷️ **Changement de type d'entité** — Modifier le type d'une entité (PERSON/LOCATION/ORG) pendant la validation CLI avec `[T]`
- ✍️ **Corrections à chaque endroit** — Les noms ajoutés, corrigés ou changés de type sont remplacés partout où ils apparaissent, y compris écrits en majuscules
- 🗑️ **Effacement complet** — `delete-mapping` efface tous les pseudonymes enregistrés d'un nom, et le journal d'effacement ne garde aucun nom

**Ce qu'elle ne propose pas :**
- ❌ Un traitement entièrement automatique sans intervention
- ❌ Une précision IA supérieure à 85 % (actuellement : F1 de 61,4 % sur des documents inédits, 82,6 % sur notre corpus de développement — nous prévoyons de l'améliorer)
- ❌ Un mode sans validation (la relecture est obligatoire)

### Feuille de route

**v1.0 (MVP — T1 2026) :** CLI assisté par IA avec validation obligatoire

**v1.1 (T1 2026) :** Effacement RGPD, pseudonymes genrés, amélioration NER, support PDF/DOCX, documentation française

**v2.0 (T1 2026) :** Interface graphique, exécutables autonomes, accessibilité WCAG AA, interface française, validation par lot, renforcement

**v2.1 (T1 2026) :** Améliorations GUI, support Excel/CSV, thème Neutral ID, précision NER, aide raccourcis clavier

**v2.2 (T3 2026) :** Choix du modèle spaCy, changement de type d'entité en validation CLI, corrections de délimitation des entités, correctif d'installation (SQLAlchemy < 2.1)

**v2.3 (T4 2026) — VERSION ACTUELLE :** Détection plus précise (Epic 10), benchmark réparé et examen final à l'aveugle, noms ajoutés ou corrigés remplacés à chaque endroit, pseudonymes personnalisés utilisés, effacement complet sans nom dans le journal d'effacement, lots plus sûrs

**v3.0 (2027+) :** Précision NLP et automatisation
- Modèle NER français affiné (objectif F1 70-85 %, contre 61,4 % sur des documents inédits actuellement)
- Option `--no-validate` pour les traitements à haute confiance
- Traitement automatique à partir d'un seuil de confiance (objectif F1 85 %+)
- Prise en charge multilingue (anglais, espagnol, allemand)

---

## ⚙️ Installation (Python / PyPI)

Consultez le [guide d'installation](https://liochandayo.github.io/RGPDpseudonymizer/installation/) pour des instructions détaillées selon votre plateforme.

### Prérequis
- **Python 3.11, 3.12 ou 3.13** (validé en CI/CD — 3.14+ pas encore testé)

### Depuis PyPI (recommandé)

```bash
pip install gdpr-pseudonymizer

# Vérifier l'installation
gdpr-pseudo --help
```

> **Remarque :** Le modèle français de spaCy (~571 Mo) se télécharge automatiquement à la première utilisation. Pour le pré-télécharger :
> ```bash
> python -m spacy download fr_core_news_lg
> ```

### Depuis les sources (développeurs)

```bash
# Cloner le dépôt
git clone https://github.com/LioChanDaYo/RGPDpseudonymizer.git
cd RGPDpseudonymizer

# Installer les dépendances via Poetry
pip install poetry>=1.7.0
poetry install

# Vérifier l'installation
poetry run gdpr-pseudo --help
```

> **Remarque :** Le modèle français de spaCy (~571 Mo) se télécharge automatiquement à la première utilisation. Pour le pré-télécharger :
> ```bash
> poetry run python -m spacy download fr_core_news_lg
> ```

### Test rapide

```bash
# Tester sur un document d'exemple
echo "Marie Dubois travaille à Paris pour Acme SA." > test.txt
gdpr-pseudo process test.txt

# Ou préciser un fichier de sortie
gdpr-pseudo process test.txt -o output.txt
```

Résultat attendu : "Leia Organa travaille à Coruscant pour Rebel Alliance."

### Fichier de configuration (facultatif)

Générez un modèle de configuration pour personnaliser le comportement par défaut :

```bash
# Générer un modèle .gdpr-pseudo.yaml dans le répertoire courant
poetry run gdpr-pseudo config --init

# Afficher la configuration en vigueur
poetry run gdpr-pseudo config
```

Exemple de `.gdpr-pseudo.yaml` :
```yaml
database:
  path: mappings.db

pseudonymization:
  theme: star_wars    # neutral, star_wars, lotr, neutral_id
  model: spacy

batch:
  workers: 4          # 1-8 (utiliser 1 pour la validation interactive)
  output_dir: null

logging:
  level: INFO
```

**Remarque :** Le mot de passe n'est jamais stocké dans les fichiers de configuration (par sécurité). Utilisez la variable d'environnement `GDPR_PSEUDO_PASSPHRASE` ou la saisie interactive. Minimum 12 caractères requis (NFR12).

---

## 📖 Documentation

**Site de documentation :** [https://liochandayo.github.io/RGPDpseudonymizer/](https://liochandayo.github.io/RGPDpseudonymizer/)

**Pour les utilisateurs :**
- 📘 [Guide d'installation](docs/installation.fr.md) — Instructions d'installation selon votre plateforme
- 📗 [Tutoriel](docs/tutorial.fr.md) — Guides pas à pas
- 📕 [Référence CLI](docs/CLI-REFERENCE.fr.md) — Documentation complète des commandes
- 📕 [Méthodologie et citation académique](docs/methodology.fr.md) — Approche technique et conformité RGPD
- ❓ [FAQ](docs/faq.fr.md) — Questions fréquentes
- 🔧 [Dépannage](docs/troubleshooting.fr.md) — Erreurs courantes et solutions

**Pour les développeurs :**
- 📚 [Référence API](docs/api-reference.fr.md) — Documentation des modules et points d'extension
- 🏗️ [Architecture](docs/architecture/) — Conception technique
- 📊 [Rapport de benchmark NLP](docs/nlp-benchmark-report.md) — Analyse de la précision NER
- 📊 [Rapport de performance](docs/qa/performance-stability-report.md) — Résultats de validation des exigences non fonctionnelles

**Pour les parties prenantes :**
- 🎨 [Positionnement et messages clés](docs/positioning-messaging-v2-assisted.md)
- 📋 [Synthèse des livrables](docs/DELIVERABLES-SUMMARY-2026-01-16.md)

---

## 🌐 Langues de l'interface

L'interface graphique et la CLI sont disponibles en **français** (par défaut) et en **anglais**, avec changement de langue en temps réel.

### Changement de langue dans l'interface graphique

Sélectionnez votre langue dans **Paramètres > Apparence > Langue**. Le changement prend effet immédiatement — aucun redémarrage nécessaire.

### Langue de la CLI

```bash
# Aide en français (par défaut sur les systèmes francophones)
gdpr-pseudo --lang fr --help

# Aide en anglais (par défaut sur les systèmes non francophones)
gdpr-pseudo --lang en --help

# Via variable d'environnement
GDPR_PSEUDO_LANG=fr gdpr-pseudo --help
```

**Ordre de priorité pour la détection de la langue :**
1. Option `--lang` (explicite)
2. Variable d'environnement `GDPR_PSEUDO_LANG`
3. Détection automatique de la locale système
4. Anglais (défaut CLI) / Français (défaut GUI)

---

## 🔬 Détails techniques

### Précision de la détection (Epic 10, octobre 2026)

**Sur des documents inédits : F1 de 61,4 %** (intervalle à 95 % : 59,3–63,6 %), rappel 60,6 %, précision 62,3 %. Il s'agit d'un examen final à l'aveugle : 30 documents français écrits par un autre auteur, dans des formats peu soignés (fils d'e-mails avec réponses citées, retours à la ligne de PDF, tableaux aplatis en texte, casse mélangée), évalués une seule fois (exécution CI 38382553368). Par type : PERSON 69,2 % F1, LOCATION 68,7 %, ORG 34,8 % ; les organisations restent le point faible.

**Pour situer :** F1 de 82,6 % sur le corpus de développement (25 documents) et de 78,1 % sur un jeu réservé (6 documents) (exécution CI 38212303870). Ces deux ensembles sont plus proches des documents sur lesquels les règles ont été construites.

Comment l'examen final a été construit, et ses limites :
- Un LLM (GPT) a écrit les 30 documents à partir d'un cahier des charges qui nommait les cas difficiles à inclure, sans citer aucun texte du corpus.
- Deux modèles (GPT et Gemini) les ont annotés indépendamment, et le mainteneur a tranché leurs désaccords.
- Le jeu a été figé avant la dernière modification de la détection, puis évalué une seule fois.
- Les documents sont synthétiques : des documents réels peuvent donner un autre résultat.

Détails : [docs/qa/ner-accuracy-report.md](docs/qa/ner-accuracy-report.md).

### Choix de la bibliothèque NLP (Story 1.2 — terminé)

Après un benchmark approfondi sur 25 documents français (entretiens et documents professionnels, 1 737 entités annotées) :

| Approche | Score F1 | Précision | Rappel | Notes |
|----------|----------|-----------|--------|-------|
| **spaCy seul** `fr_core_news_lg` | 29,5 % | 27,0 % | 32,7 % | Ligne de base (Story 1.2) |
| **Hybride** (spaCy + regex) | 59,97 % | 48,17 % | 79,45 % | Story 5.3 (voir la note sur le calcul) |
| **Hybride (v2.2.0)** | **58,53 %** | 48,42 % | 73,98 % | Calculé comme l'application normalise les entités |

Par type d'entité (v2.2.0) : PERSON 72,9 % F1, LOCATION 45,0 %, ORG 12,9 %. La détection des organisations est le point faible : des intitulés de poste comme CTO, DPO ou RSSI sont souvent pris pour des entreprises.

**Comment ces chiffres sont calculés (corrigé en octobre 2026).** L'application retire les titres et les prépositions avant de pseudonymiser (« Mme Isabelle Moreau » est traitée comme « Isabelle Moreau », « à Paris » comme « Paris »), et le benchmark évalue désormais les détections de la même façon. Jusque-là, l'évaluateur comparait le texte brut : chaque « Mme Isabelle Moreau » correctement détectée comptait comme un oubli plus une fausse alerte. Avec ce calcul strict, le même détecteur mesurait environ 32 % F1, un chiffre brièvement publié sur cette page en octobre 2026 ; il sous-estimait la détection en usage réel. Le chiffre de la Story 5.3 (59,97 %) semble avoir été mesuré avec une comparaison tenant compte des titres, et il est cohérent avec les 58,53 % de la v2.2.0. Chaque chiffre du tableau ci-dessus a été mesuré avec `pytest tests/accuracy -m accuracy -s` sur la version qu'il indique.

**Deux précautions de lecture.** Ces chiffres proviennent d'un seul corpus de 25 documents français (entretiens et documents professionnels), dont une partie de la vérité terrain a été annotée automatiquement avec les propres expressions régulières de l'outil, ce qui fausse les résultats dans les deux sens. Et ils ne mesurent que la *pré-détection* : c'est la validation obligatoire qui garantit un résultat final correct.

**L'Epic 10 (octobre 2026)** a réparé ce corpus de test à partir de consignes d'annotation écrites, ajouté un jeu réservé et l'examen final à l'aveugle ci-dessus, et amélioré la détection des organisations. Un modèle NER français affiné reste l'objectif de la v3.0 (F1 70-85 %).

**Progression de la précision :** Story 7.5 a ajouté 12 mots-clés de détection ORG, la désambiguïsation POS pour le dictionnaire géographique et 7 lieux internationaux — réduisant le taux de faux négatifs LOCATION de 27,42 % à 12,90 %.

**Solution retenue :**
- ✅ **Approche hybride** (NLP + regex + dictionnaire géographique + désambiguïsation POS)
- ✅ **Validation obligatoire** pour une précision finale de 100 %
- 📅 **Affinage du modèle** reporté à la v3.0 (objectif F1 70-85 %, nécessite des données d'entraînement issues des validations en v1.x/v2.x)

Analyse complète : [docs/qa/ner-accuracy-report.md](docs/qa/ner-accuracy-report.md) | Ligne de base historique : [docs/nlp-benchmark-report.md](docs/nlp-benchmark-report.md)

### Processus de validation (Story 1.7 — terminé)

L'interface de validation offre un parcours intuitif piloté au clavier pour passer en revue les entités détectées :

**Fonctionnalités :**
- ✅ **Regroupement par type** — Les entités sont présentées dans un ordre logique : PERSON → ORG → LOCATION
- ✅ **Affichage du contexte** — 10 mots avant et après chaque entité, avec mise en surbrillance
- ✅ **Scores de confiance** — Code couleur selon la confiance du modèle spaCy (vert > 80 %, jaune 60-80 %, rouge < 60 %)
- ✅ **Raccourcis clavier** — Actions à une touche : [Espace] Confirmer, [R] Rejeter, [E] Modifier, [T] Changer le type, [A] Ajouter, [C] Changer le pseudonyme
- ✅ **Actions groupées** — Accepter ou rejeter toutes les entités d'un type en une fois (Maj+A/R) avec affichage du nombre d'entités traitées
- ✅ **Indicateur de défilement des contextes** — Points indicateurs (`● ○ ○ ○ ○`) montrant la position courante ; mention `[Press X to cycle]` pour faciliter la découverte de la touche X
- ✅ **Aide intégrée** — Appuyez sur [H] pour afficher tous les raccourcis
- ✅ **Performance** — Moins de 2 minutes pour un document type de 20-30 entités

**Étapes du processus :**
1. Écran récapitulatif (nombre d'entités par type)
2. Revue des entités type par type, avec contexte
3. Signalement des entités ambiguës pour examen attentif
4. Confirmation finale avec résumé des modifications
5. Traitement du document avec les entités validées

**Déduplication (Story 1.9) :** Les entités en double sont regroupées — vous validez une fois, la décision s'applique à toutes les occurrences (réduction de 66 % du temps pour les documents longs).

**Regroupement des variantes (Story 4.6) :** Les différentes formes d'une même entité sont automatiquement fusionnées en un seul élément à valider. « Marie Dubois », « Pr. Dubois » et « Dubois » apparaissent comme un seul élément, avec la mention « Apparaît aussi sous : ». Ce regroupement évite le pontage transitif Union-Find lorsque des noms de famille sont partagés par des personnes différentes.

---

### Technologies utilisées

| Composant | Technologie | Version | Rôle |
|-----------|------------|---------|------|
| **Environnement d'exécution** | Python | 3.11-3.13 | Validé en CI/CD (3.14+ pas encore testé) |
| **Bibliothèque NLP** | spaCy | 3.8.0 | Détection d'entités en français (fr_core_news_lg) |
| **CLI** | Typer | 0.9+ | Interface en ligne de commande |
| **Base de données** | SQLite | 3.35+ | Stockage local des tables de correspondance (mode WAL) |
| **Chiffrement** | cryptography (AESSIV) | 44.0+ | Chiffrement AES-256-SIV des champs sensibles (dérivation PBKDF2, protégé par mot de passe) |
| **ORM** | SQLAlchemy | 2.0.x (<2.1) | Couche d'abstraction base de données et gestion des sessions |
| **Interface graphique** | PySide6 | 6.7+ | Application de bureau (optionnel : `pip install gdpr-pseudonymizer[gui]`) |
| **Interface de validation** | rich | 13.7+ | Revue interactive des entités en CLI |
| **Saisie clavier** | readchar | 4.2+ | Capture de touche unique pour la validation |
| **Tests** | pytest | 7.4+ | Tests unitaires et d'intégration |
| **CI/CD** | GitHub Actions | N/A | Tests automatisés (Windows/Mac/Linux) |

---

## 🤔 Pourquoi une assistance IA plutôt qu'une automatisation complète ?

**En bref :** La confidentialité et la conformité exigent un contrôle humain.

**En détail :**
1. **Solidité juridique au regard du RGPD** — La relecture humaine fournit une piste d'audit opposable
2. **Aucun faux négatif** — L'IA laisse passer des entités ; l'humain les rattrape (couverture à 100 %)
3. **Limites actuelles du NLP** — Les modèles français sur des documents d'entretiens ou professionnels : 29,5 % F1 de base (approche hybride : F1 de 61,4 % et rappel de 60,6 % sur des documents inédits, F1 de 82,6 % sur notre corpus de développement ; les organisations sont le point faible ; amélioration prévue)
4. **Mieux que les alternatives :**
   - ✅ **vs rédaction manuelle :** Plus de 50 % de temps gagné grâce à la détection préalable
   - ✅ **vs services cloud :** Traitement 100 % local, aucune fuite de données
   - ✅ **vs outils entièrement automatiques :** Précision de 100 % grâce à la relecture humaine

**Témoignage :**
> « Je TIENS à la relecture humaine pour des raisons de conformité. L'IA me fait gagner du temps en repérant les entités à l'avance, mais c'est moi qui garde la main sur la décision finale. » — Responsable conformité

---

## 🎯 Exemples d'utilisation

### 1. **Recherche universitaire et conformité éthique**
**Contexte :** Un chercheur doit pseudonymiser 50 transcriptions d'entretiens pour obtenir l'aval de son comité d'éthique.

**Sans GDPR Pseudonymizer :**
- ❌ Rédaction manuelle : 16-25 heures
- ❌ Perte de la cohérence du document pour l'analyse
- ❌ Risque d'erreur dû à la fatigue

**Avec GDPR Pseudonymizer :**
- ✅ Détection préalable par l'IA : environ 30 min de traitement
- ✅ Relecture humaine : environ 90 min (50 documents × environ 2 min chacun)
- ✅ Total : **2-3 heures** (plus de 85 % de temps gagné)
- ✅ Journal d'audit pour le comité d'éthique

---

### 2. **Analyse de documents RH**
**Contexte :** Une équipe RH souhaite analyser les retours de ses collaborateurs avec ChatGPT.

**Sans GDPR Pseudonymizer :**
- ❌ Impossible d'utiliser ChatGPT (violation du RGPD — les noms des employés seraient exposés)
- ❌ Analyse manuelle uniquement (lente, perspectives limitées)

**Avec GDPR Pseudonymizer :**
- ✅ Pseudonymisation en local (noms des employés → pseudonymes)
- ✅ Transmission à ChatGPT en toute sécurité (aucune donnée personnelle exposée)
- ✅ Analyses IA obtenues dans le respect du RGPD

---

### 3. **Préparation de documents juridiques**
**Contexte :** Un cabinet d'avocats prépare des pièces pour une recherche juridique assistée par IA.

**Sans GDPR Pseudonymizer :**
- ❌ Service de pseudonymisation cloud (risque lié au tiers)
- ❌ Rédaction manuelle (heures facturées coûteuses)

**Avec GDPR Pseudonymizer :**
- ✅ Traitement 100 % local (secret professionnel préservé)
- ✅ Précision vérifiée par l'humain (solidité juridique)
- ✅ Correspondances réversibles (dé-pseudonymisation possible si nécessaire)

---

## ⚖️ Conformité RGPD

### Comment GDPR Pseudonymizer contribue à la conformité

| Exigence RGPD | Mise en œuvre |
|----------------|---------------|
| **Art. 25 — Protection des données dès la conception** | Traitement local, aucune dépendance cloud, stockage chiffré |
| **Art. 30 — Registre des traitements** | Journaux d'audit complets (Story 2.5) : table d'opérations traçant horodatage, fichiers traités, nombre d'entités, version du modèle, thème, succès/échec, durée de traitement ; export JSON/CSV pour le reporting de conformité |
| **Art. 32 — Mesures de sécurité** | Chiffrement AES-256-SIV avec dérivation de clé PBKDF2 (210 000 itérations), stockage protégé par mot de passe, chiffrement au niveau des colonnes pour les champs sensibles |
| **Art. 35 — Analyse d'impact** | Méthodologie transparente, approche citable pour la documentation d'une AIPD |
| **Considérant 26 — Pseudonymisation** | Correspondance cohérente des pseudonymes, réversibilité par mot de passe |

### Ce que signifie la pseudonymisation au sens juridique

**Selon l'article 4(5) du RGPD :**
> « La pseudonymisation désigne le traitement de données à caractère personnel de telle façon que celles-ci ne puissent plus être attribuées à une personne concernée précise **sans avoir recours à des informations supplémentaires**, pour autant que ces informations supplémentaires soient conservées séparément. »

**L'approche de GDPR Pseudonymizer :**
- ✅ **Remplacement des données personnelles :** Noms, lieux, organisations → pseudonymes
- ✅ **Stockage séparé :** Table de correspondance chiffrée par mot de passe, distincte des documents
- ✅ **Réversibilité :** Les utilisateurs autorisés peuvent dé-pseudonymiser grâce au mot de passe
- ⚠️ **Attention :** La pseudonymisation réduit le risque mais ne rend **pas** les données anonymes

**Recommandation :** Consultez votre délégué à la protection des données (DPD) pour des conseils de conformité adaptés à votre situation.

---

## 🛠️ État du développement

**Epics 1-7, 10 et 11 terminés** — la version actuelle v2.3.2 (novembre 2026) affiche pendant la validation des entités le pseudonyme qui est écrit. La v2.3.1 (novembre 2026) a clôturé l'Epic 11 : correctifs de sécurité sur les pseudonymes, phrase secrète vérifiée dès le départ dans l'application de bureau, Python 3.11 à 3.13. La v2.3.0 (novembre 2026) a clôturé l'Epic 10 ; la v2.1.0 (mars 2026), l'Epic 7.

- ✅ **Epic 1 :** Fondations et validation NLP (9 stories) — Intégration spaCy, interface de validation, détection hybride, déduplication des entités
- ✅ **Epic 2 :** Moteur de pseudonymisation (9 stories) — Bibliothèques de pseudonymes, chiffrement, journaux d'audit, traitement par lot, correspondance 1:1 RGPD
- ✅ **Epic 3 :** Interface CLI et traitement par lot (7 stories) — 8 commandes CLI, suivi de progression, fichiers de configuration, traitement parallèle, perfectionnement UX
- ✅ **Epic 4 :** Préparation au lancement (8 stories) — Validation de l'utilité LLM, tests multi-plateformes, documentation, suite de précision NER, validation des performances, intégration des retours bêta, refactorisation, préparation au lancement
- ✅ **Epic 5 :** Améliorations et conformité RGPD (7 stories) — Effacement article 17 RGPD, pseudonymes tenant compte du genre, travail sur la précision NER (nettoyage des annotations, expressions régulières enrichies, dictionnaire géographique), traduction française de la documentation, support PDF/DOCX, perfectionnement CLI et benchmarks, release v1.1
- ✅ **Epic 6 :** v2.0 Interface graphique et accessibilité (9 stories) — Application de bureau PySide6, validation visuelle, traitement par lot GUI, i18n, WCAG AA, exécutables autonomes
  - ✅ Story 6.1 : Architecture UX et sélection du framework GUI
  - ✅ Story 6.2 : Fondations de l'application GUI (fenêtre principale, thèmes, écran d'accueil, paramètres, 77 tests GUI)
  - ✅ Story 6.3 : Workflow de traitement de documents (dialogue de phrase secrète, worker de traitement, écran de résultats, 45 nouveaux tests GUI)
  - ✅ Story 6.4 : Interface visuelle de validation des entités (éditeur d'entités, panneau latéral, état de validation avec annuler/rétablir, 72 nouveaux tests GUI)
  - ✅ Story 6.5 : Traitement par lot et gestion de configuration (écran de traitement par lot, gestion de la base de données, améliorations des paramètres, 40 nouveaux tests)
  - ✅ Story 6.6 : Internationalisation et interface française (i18n double voie : Qt Linguist + gettext, 267 chaînes GUI, ~50 chaînes CLI, changement de langue en temps réel, 53 nouveaux tests)
  - ✅ Story 6.7 : Accessibilité (WCAG 2.1 niveau AA) — navigation au clavier, support des lecteurs d'écran, mode contraste élevé, palette adaptée au daltonisme, mise à l'échelle DPI, 33 tests d'accessibilité
  - ✅ Story 6.7.1 : Renforcement du traitement et sécurité — Assainissement des DCP dans les messages d'erreur, gestion typée des exceptions, refactorisation DRY, comptage d'entités par document (correctif DATA-001), 26 nouveaux tests
  - ✅ Story 6.7.2 : Opérations base de données en arrière-plan — DatabaseWorker (QRunnable) pour les opérations liste/recherche/suppression/export, stratégie d'annulation-remplacement, recherche anti-rebond 300 ms, routage par seuil, indicateur de chargement, 38 nouveaux tests
  - ✅ Story 6.7.3 : Validation par document en lot — Validation interactive des entités par document en mode lot, navigation Précédent/Suivant, annulation avec affichage des statuts, 21 nouveaux tests
  - ✅ Story 6.8 : Exécutables autonomes et distribution — Builds PyInstaller, installeur NSIS (Windows), DMG (macOS), AppImage (Linux), workflow CI
  - ✅ Story 6.9 : Préparation de la version v2.0 — Bump de version, CHANGELOG, mises à jour de la documentation, coordination de la publication
- ✅ **Epic 7 :** v2.1 Améliorations GUI, Excel/CSV et précision NER (7 stories) — Validation unique par entité, aide raccourcis clavier, persistance du chemin BDD, thème Neutral ID, support Excel/CSV, enrichissement regex NER et désambiguïsation POS, tests d'intégration, release v2.1
  - ✅ Story 7.1 : Améliorations UX de la validation (validation unique par entité, bouton masquer les confirmées)
  - ✅ Story 7.2 : Découvrabilité GUI (dialogue F1, synchronisation paramètres, persistance chemin BDD)
  - ✅ Story 7.3 : Thème Neutral ID (identifiants séquentiels)
  - ✅ Story 7.4 : Support formats Excel et CSV (pipeline tabulaire)
  - ✅ Story 7.5 : Enrichissement regex NER et désambiguïsation POS
  - ✅ Story 7.6 : Tests d'intégration qualité et compatibilité
  - ✅ Story 7.7 : Préparation de la release v2.1
- ✅ **Epic 10 :** v2.3 Gains rapides de précision de détection — benchmark réparé et jeu de validation séparé, examen final à l'aveugle avec intervalles de confiance, corrections de chevauchement et de délimitation, moins de faux lieux, prise en charge des salutations et des organisations suivies d'un lieu, correspondances tenant compte du type, noms ajoutés ou corrigés remplacés à chaque endroit, pseudonymes personnalisés, journal d'effacement sans noms, corrections des lots, release v2.3
- **Total :** 60 stories, 1 670+ tests, 86 %+ de couverture, tous les contrôles qualité au vert

---

## 🤝 Contribuer

Les contributions sont les bienvenues ! Consultez [CONTRIBUTING.md](CONTRIBUTING.md) pour en savoir plus sur :
- Les signalements de bugs et demandes de fonctionnalités
- La mise en place de l'environnement de développement et les exigences qualité
- Le processus de pull request et le format des messages de commit

Merci de lire notre [code de conduite](CODE_OF_CONDUCT.md) avant de participer.

---

## 📧 Contact et support

**Responsable du projet :** Lionel Deveaux — [@LioChanDaYo](https://github.com/LioChanDaYo)

**Pour vos questions et demandes de support :**
- 💬 [GitHub Discussions](https://github.com/LioChanDaYo/RGPDpseudonymizer/discussions) — Questions générales, retours d'expérience
- 🐛 [GitHub Issues](https://github.com/LioChanDaYo/RGPDpseudonymizer/issues) — Signalements de bugs, suggestions de fonctionnalités
- 📖 [SUPPORT.md](SUPPORT.md) — Processus de support et aide au diagnostic

---

## 📜 Licence

Ce projet est distribué sous la [licence MIT](LICENSE).

---

## 🙏 Remerciements

**Construit avec :**
- [spaCy](https://spacy.io/) — Bibliothèque NLP de niveau industriel
- [Typer](https://typer.tiangolo.com/) — Framework CLI moderne
- [rich](https://rich.readthedocs.io/) — Mise en forme élégante en terminal

**Sources d'inspiration :**
- Les principes de protection des données dès la conception du RGPD
- Les exigences éthiques de la recherche universitaire
- Le besoin concret d'analyser des documents par IA sans compromettre la confidentialité

**Méthodologie :**
- Développé avec le framework [BMAD-METHOD™](https://bmad.ai)
- Élicitation interactive et validation multi-perspectives

---

## ⚠️ Avertissement

**GDPR Pseudonymizer est un outil d'aide à la conformité RGPD. Il ne constitue en aucun cas un conseil juridique.**

**Points importants :**
- ⚠️ La pseudonymisation réduit le risque mais n'est pas une anonymisation
- ⚠️ Vous restez responsable du traitement au sens du RGPD
- ⚠️ Consultez votre DPD ou votre conseil juridique pour toute question de conformité
- ⚠️ La relecture humaine est OBLIGATOIRE — ne sautez pas les étapes de validation
- ⚠️ Testez rigoureusement avant toute mise en production

**Limitations actuelles :**
- Détection IA : F1 de 61,4 % sur des documents inédits (82,6 % sur notre corpus de développement), pas 85 %+ ; amélioration prévue
- Validation requise pour TOUS les documents (pas facultative)
- Documents en français uniquement (anglais, espagnol, etc. dans les versions futures)
- Formats supportés : .txt, .md, .pdf, .docx, .xlsx, .csv (PDF/DOCX/Excel nécessitent des extras optionnels : `pip install gdpr-pseudonymizer[formats]`)
> Attention : les tableurs (.xlsx, .csv) ne seront plus acceptés à partir de la version 3.0. Un nom seul dans une cellule peut rester en clair : vérifiez à la main chaque fichier produit.
- Les formules Excel sont lues comme valeurs affichées en cache ; les chaînes de formule ne sont pas préservées dans la sortie pseudonymisée
- Le format binaire .xls (Excel 97-2003) n'est pas supporté — enregistrez d'abord au format .xlsx

---

## 🧪 Tests

### Lancer les tests

Le projet comprend des tests unitaires et d'intégration couvrant le processus de validation, la détection NLP et les fonctionnalités principales.

**Note pour les utilisateurs Windows :** En raison de violations d'accès connues avec spaCy sous Windows ([spaCy issue #12659](https://github.com/explosion/spaCy/issues/12659)), la CI Windows n'exécute que les tests indépendants de spaCy. La suite complète tourne sous Linux/macOS.

**Lancer tous les tests :**
```bash
poetry run pytest -v
```

**Tests unitaires uniquement :**
```bash
poetry run pytest tests/unit/ -v
```

**Tests d'intégration uniquement :**
```bash
poetry run pytest tests/integration/ -v
```

**Tests de validation de la précision (nécessite le modèle spaCy) :**
```bash
poetry run pytest tests/accuracy/ -v -m accuracy -s
```

**Tests de performance et de stabilité (nécessite le modèle spaCy) :**
```bash
# Tous les tests de performance (stabilité, mémoire, démarrage, stress)
poetry run pytest tests/performance/ -v -s -p no:benchmark --timeout=600

# Tests de benchmark uniquement (pytest-benchmark)
poetry run pytest tests/performance/ --benchmark-only -v -s
```

**Avec rapport de couverture :**
```bash
poetry run pytest --cov=gdpr_pseudonymizer --cov-report=term-missing --cov-report=html
```

**Tests d'intégration du processus de validation :**
```bash
poetry run pytest tests/integration/test_validation_workflow_integration.py -v
```

**Contrôles qualité :**
```bash
# Vérification du formatage
poetry run black --check gdpr_pseudonymizer tests

# Formatage automatique
poetry run black gdpr_pseudonymizer tests

# Vérification du linting
poetry run ruff check gdpr_pseudonymizer tests

# Vérification des types
poetry run mypy gdpr_pseudonymizer
```

**Tests compatibles Windows uniquement (sans dépendance à spaCy) :**
```bash
# Tests unitaires sans spaCy (reproduit la CI Windows)
poetry run pytest tests/unit/test_benchmark_nlp.py tests/unit/test_config_manager.py tests/unit/test_data_models.py tests/unit/test_file_handler.py tests/unit/test_logger.py tests/unit/test_naive_processor.py tests/unit/test_name_dictionary.py tests/unit/test_process_command.py tests/unit/test_project_config.py tests/unit/test_regex_matcher.py tests/unit/test_validation_models.py tests/unit/test_validation_stub.py -v

# Tests d'intégration du processus de validation (compatibles Windows)
poetry run pytest tests/integration/test_validation_workflow_integration.py -v
```

### Couverture des tests

- **Tests unitaires :** 977+ tests couvrant les modèles de validation, les composants d'interface, le chiffrement, les opérations de base de données, les journaux d'audit, le suivi de progression, la détection de genre, l'indicateur de défilement des contextes et la logique métier
- **Tests d'intégration :** 90 tests couvrant les parcours de bout en bout, dont la validation (Story 2.0.1), les opérations sur base chiffrée (Story 2.4), la logique de composition et la détection hybride
- **Tests de précision :** 22 tests mesurant la précision NER sur un corpus de référence de 25 documents (Story 4.4)
- **Tests de performance :** 19 tests validant toutes les exigences non fonctionnelles — benchmarks par document (NFR1), benchmarks de détection d'entités, traitement par lot (NFR2), profilage mémoire (NFR4), temps de démarrage (NFR5), stabilité et taux d'erreur (NFR6), tests de charge (Story 4.5)
- **Couverture actuelle :** 86 %+ sur l'ensemble des modules (100 % pour le module de progression, 91,41 % pour AuditRepository)
- **Total :** 1 670+ tests
- **CI/CD :** Tests exécutés sur Python 3.11-3.13, sous Windows, macOS et Linux
- **Contrôles qualité :** Tous validés (Black, Ruff, mypy, pytest)

### Principaux scénarios des tests d'intégration

La suite de tests d'intégration couvre :

**Processus de validation (19 tests) :**
- ✅ Parcours complet : détection des entités → récapitulatif → revue → confirmation
- ✅ Actions utilisateur : confirmer (Espace), rejeter (R), modifier (E), ajouter une entité (A), changer le pseudonyme (C), parcourir les contextes (X)
- ✅ Transitions d'état : PENDING → CONFIRMED/REJECTED/MODIFIED
- ✅ Déduplication des entités avec revue groupée
- ✅ Cas limites : documents vides, documents volumineux (320+ entités), interruption Ctrl+C, saisie invalide
- ✅ Actions groupées : Accepter tout le type (Maj+A), Rejeter tout le type (Maj+R), avec demande de confirmation
- ✅ Simulation d'interactions : simulation complète des saisies clavier et des invites

**Base de données chiffrée (9 tests) :**
- ✅ Parcours complet : init → open → save → query → close
- ✅ Cohérence inter-sessions : une même mot de passe retrouve les mêmes données
- ✅ Idempotence : des requêtes multiples retournent les mêmes résultats
- ✅ Données chiffrées au repos : les champs sensibles sont stockés chiffrés dans SQLite
- ✅ Logique de composition intégrée : requêtes sur les composants chiffrés
- ✅ Intégration des dépôts : tous les dépôts (correspondance, audit, métadonnées) fonctionnent avec la session chiffrée
- ✅ Lectures concurrentes : le mode WAL permet plusieurs lecteurs simultanés
- ✅ Index : vérification de l'optimisation des performances de requête
- ✅ Rollback en traitement par lot : intégrité transactionnelle en cas d'erreur

---

## 📊 Métriques du projet (au 2026-03-17)

| Métrique | Valeur | Statut |
|----------|--------|--------|
| **Avancement** | v2.3.2 | ✅ Epics 1-7, 10 et 11 terminés |
| **Stories terminées** | 60 (Epics 1-7) | ✅ Tous les epics terminés |
| **Utilité LLM (NFR10)** | 4,27/5,0 (85,4 %) | ✅ VALIDÉ (seuil : 80 %) |
| **Succès d'installation (NFR3)** | 87,5 % (7/8 plateformes) | ✅ VALIDÉ (seuil : 85 %) |
| **Première pseudonymisation (NFR14)** | 100 % en moins de 30 min | ✅ VALIDÉ (seuil : 80 %) |
| **Bugs critiques trouvés** | 1 (Story 2.8) | ✅ RÉSOLU — Epic 3 débloqué |
| **Corpus de test** | 25 documents, 1 737 entités | ✅ Complet (après nettoyage) |
| **Précision NLP (ligne de base)** | 29,5 % F1 (spaCy seul) | ✅ Mesuré (Story 1.2) |
| **Précision hybride (NLP+Regex)** | F1 de 61,4 % sur des documents inédits (examen final, exécution CI 38382553368) ; 82,6 % sur le corpus de développement, 78,1 % sur le jeu réservé (exécution CI 38212303870) | ⚠️ Sous l'objectif — amélioration prévue |
| **Précision finale (IA+Humain)** | 100 % (validé) | 🎯 Par conception |
| **Bibliothèques de pseudonymes** | 3 thèmes (2 426 noms + 240 lieux + 588 organisations) | ✅ Stories 2.1, 3.0, 4.6 terminées |
| **Résolution par composition** | Opérationnelle (réutilisation des composants + suppression des titres + noms composés) | ✅ Stories 2.2, 2.3 terminées |
| **Traitement par lot** | Architecture validée (multiprocessing.Pool, accélération 1,17x-2,5x) | ✅ Story 2.7 terminé |
| **Stockage chiffré** | AES-256-SIV avec protection par mot de passe (PBKDF2 210 000 itérations) | ✅ Story 2.4 terminé |
| **Journaux d'audit** | Conformité article 30 RGPD (table d'opérations + export JSON/CSV) | ✅ Story 2.5 terminé |
| **Interface de validation** | Opérationnelle avec déduplication | ✅ Stories 1.7, 1.9 terminées |
| **Temps de validation** | < 2 min (20-30 entités), < 5 min (100 entités) | ✅ Objectifs atteints |
| **Performance mono-document (NFR1)** | environ 6 s en moyenne pour 3 500 mots | ✅ VALIDÉ (seuil < 30 s, marge de 80 %) |
| **Performance par lot (NFR2)** | environ 5 min pour 50 documents | ✅ VALIDÉ (seuil < 30 min, marge de 83 %) |
| **Utilisation mémoire (NFR4)** | environ 1 Go de pic mesuré par Python | ✅ VALIDÉ (seuil < 8 Go) |
| **Démarrage CLI (NFR5)** | 0,56 s (help), 6,0 s (démarrage à froid avec modèle) | ✅ VALIDÉ (< 5 s pour le démarrage CLI) |
| **Taux d'erreur (NFR6)** | environ 0 % d'erreurs inattendues | ✅ VALIDÉ (seuil < 10 %) |
| **Couverture de test** | 1 670+ tests (dont 393 GUI), 86 %+ de couverture | ✅ Tous les contrôles qualité validés |
| **Contrôles qualité** | Ruff, mypy, pytest | ✅ Tous validés (0 problème) |
| **Langues GUI/CLI** | Français (défaut), Anglais | 🌐 Changement en temps réel (Story 6.6) |
| **Langues de documents** | Français | 🇫🇷 v1.0 uniquement |
| **Formats** | .txt, .md, .pdf, .docx, .xlsx, .csv | 📝 PDF/DOCX/Excel via extras optionnels |

---

## 🔗 Liens rapides

- 📘 [PRD complet](docs/.ignore/prd.md) — Exigences produit détaillées
- 📊 [Rapport de benchmark](docs/nlp-benchmark-report.md) — Analyse de la précision NLP
- 🎨 [Positionnement](docs/positioning-messaging-v2-assisted.md) — Stratégie marketing et messages clés
- 🏗️ [Architecture](docs/architecture/) — Conception technique
- 📋 [Checklist d'approbation](docs/PM-APPROVAL-CHECKLIST.md) — Suivi des décisions PM

---

**Dernière mise à jour :** 2026-11-17 (v2.3.2 — la validation des entités affiche le pseudonyme qui est écrit, installeur Windows corrigé)
