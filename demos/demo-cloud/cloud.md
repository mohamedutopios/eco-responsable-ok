# Rapports carbone des fournisseurs cloud

Les hyperscalers (AWS, Microsoft Azure, Google Cloud) proposent des **outils natifs permettant d'estimer l'empreinte carbone des infrastructures et des services cloud consommés par leurs clients**.

Ces outils sont particulièrement intéressants dans le cadre d'une mission d'audit **Green IT, numérique responsable ou GreenOps**.

Ils permettent notamment de déterminer :

- Les émissions de gaz à effet de serre en kgCO₂e ou tCO₂e.
- Les services cloud les plus émetteurs.
- Les régions géographiques les plus impactantes.
- L'évolution mensuelle de l'empreinte carbone.
- Les possibilités de réduction de cette empreinte.

## 1. Les trois principaux outils

| Fonctionnalité | AWS | Microsoft Azure | Google Cloud |
|---|---|---|---|
| **Outil** | AWS Sustainability | Azure Carbon Optimization | Carbon Footprint |
| Accès | [Console AWS](https://us-east-1.console.aws.amazon.com/sustainability) | [Portail Azure](https://portal.azure.com/) | [Console GCP](https://console.cloud.google.com/carbon?hl=fr) |
| Émissions par service | ✅ | ✅ | ✅ |
| Émissions par région | ✅ | ✅ | ✅ |
| Granularité | Compte | Ressource individuelle | Projet |
| Scope 1, 2 et 3 | ✅ | ✅ | ✅ |
| Actualisation | Mensuelle | Mensuelle | Mensuelle |
| Export | CSV, Parquet, S3 | CSV | BigQuery |
| Automatisation | API AWS | API REST | API BigQuery |
| Installation d'un agent | Non | Non | Non |

Sources officielles des trois fournisseurs. [aws.amazon.com](https://aws.amazon.com/sustainability/tools/console/?utm_source=chatgpt.com)

## 2. AWS — AWS Sustainability

Anciennement appelé **Customer Carbon Footprint Tool (CCFT)**, cet outil a été remplacé par AWS Sustainability en 2026.

Il permet d'analyser les émissions associées notamment aux services suivants :

- EC2
- S3
- RDS
- CloudFront
- Lambda

Il permet également de suivre les prélèvements d'eau associés à l'utilisation d'AWS. [CCFT Release Notes](https://docs.aws.amazon.com/pdfs/ccft/latest/releasenotes/ccft-releasenotes.pdf?utm_source=chatgpt.com#page=5)

### Comment y accéder ?

1. Se connecter à la [console AWS Sustainability](https://us-east-1.console.aws.amazon.com/sustainability).
2. Sélectionner **Carbon emissions**.
3. Sélectionner la période d'analyse.
4. Filtrer par région, service ou compte.
5. Exporter le rapport.

### Permissions IAM nécessaires

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "sustainability:GetEstimatedCarbonEmissions",
        "sustainability:GetEstimatedCarbonEmissionsDimensionValues"
      ],
      "Resource": "*"
    }
  ]
}
```

Ces permissions permettent de consulter les données carbone sans donner accès aux données financières. [AWS Sustainability](https://docs.aws.amazon.com/sustainability/latest/userguide/setting-up.html?utm_source=chatgpt.com)

**Documentation**

- [Présentation AWS Sustainability](https://aws.amazon.com/sustainability/tools/console/)
- [Documentation technique](https://docs.aws.amazon.com/sustainability/latest/userguide/)
- [Export CSV](https://docs.aws.amazon.com/sustainability/latest/userguide/csv-reports.html)
- [API AWS Sustainability](https://docs.aws.amazon.com/sustainability/latest/APIReference/Welcome.html)

## 3. Microsoft Azure — Carbon Optimization

C'est celui que je trouve particulièrement intéressant pour réaliser un **diagnostic technique détaillé chez un client**, car il permet de descendre jusqu'à la ressource individuelle.

Il fournit également des recommandations d'optimisation avec une estimation des économies financières et carbone associées. [Microsoft Learn](https://learn.microsoft.com/en-us/azure/carbon-optimization/overview?utm_source=chatgpt.com)

### Exemple de données exploitables

*Données fictives à titre d'illustration.*

| Ressource | Type | Émissions mensuelles |
|---|---|---:|
| vm-prod-01 | Machine virtuelle | 45 kgCO₂e |
| vm-dev-01 | Machine virtuelle | 28 kgCO₂e |
| sql-production | Azure SQL | 32 kgCO₂e |
| storage-backup | Stockage | 15 kgCO₂e |
| **Total** | | **120 kgCO₂e** |

### Comment y accéder ?

1. Ouvrir le [portail Azure](https://portal.azure.com/).
2. Rechercher `Carbon optimization`.
3. Sélectionner les abonnements concernés.
4. Consulter les différentes rubriques.

| Rubrique | Utilité |
|---|---|
| Emissions Trends | Évolution des émissions |
| Emissions Details | Analyse détaillée par ressource |
| Emission Reductions | Recommandations de réduction |
| Export to CSV | Extraction des données |

Le rôle **Carbon Optimization Reader** permet de consulter les émissions au niveau de l'abonnement. Des permissions supplémentaires sont nécessaires pour consulter les recommandations.

L'outil est gratuit et conserve un historique de 12 mois. [Microsoft Learn](https://learn.microsoft.com/azure/carbon-optimization/permissions?utm_source=chatgpt.com)

**Documentation**

- [Azure Carbon Optimization](https://learn.microsoft.com/fr-fr/azure/carbon-optimization/overview)
- [Gestion des permissions](https://learn.microsoft.com/fr-fr/azure/carbon-optimization/permissions)
- [Export des données CSV](https://learn.microsoft.com/fr-fr/azure/carbon-optimization/export-data)

> **Attention** — Microsoft prévoit le retrait de son ancien outil Power BI, Emissions Impact Dashboard for Azure, le 31 mars 2027. Il est préférable de privilégier Carbon Optimization. [Microsoft Learn](https://learn.microsoft.com/en-us/industry/well-architected/sustainability/emissions-impact-dashboard-overview?utm_source=chatgpt.com)

## 4. Google Cloud — Carbon Footprint

Google Cloud propose un tableau de bord permettant d'analyser les émissions par :

- Projet GCP.
- Région géographique.
- Produit ou service.
- Mois.
- Scope d'émission.

Google propose également des recommandations pour identifier les projets inutilisés ou abandonnés.

### Comment y accéder ?

1. Ouvrir [Google Cloud Carbon Footprint](https://console.cloud.google.com/carbon?hl=fr).
2. Sélectionner le compte de facturation.
3. Consulter les rapports.
4. Configurer éventuellement un export vers BigQuery.

Le rôle IAM dédié est :

```text
roles/billing.carbonViewer
```

Les données sont calculées automatiquement et peuvent nécessiter jusqu'à 21 jours après la fin du mois pour être disponibles. Les traitements et le stockage dans BigQuery peuvent engendrer des coûts. [docs.cloud.google.com](https://docs.cloud.google.com/carbon-footprint/docs/view-carbon-data?hl=fr\&utm_source=chatgpt.com)

**Documentation**

- [Présentation de Carbon Footprint](https://cloud.google.com/carbon-footprint?hl=fr)
- [Consulter les rapports](https://docs.cloud.google.com/carbon-footprint/docs/view-carbon-data?hl=fr)
- [Méthodologie de calcul](https://docs.cloud.google.com/carbon-footprint/docs/methodology?hl=fr)
- [Exporter vers BigQuery](https://docs.cloud.google.com/carbon-footprint/docs/export?hl=fr)

## 5. Comment ces fournisseurs calculent-ils les émissions ?

Les fournisseurs utilisent leurs données internes de consommation énergétique, leurs caractéristiques matérielles et les données d'utilisation des clients pour attribuer une partie de leurs émissions à chaque client.

Ils s'appuient notamment sur les trois scopes du **GHG Protocol**.

| Scope du fournisseur | Origine des émissions | Exemple |
|---|---|---|
| Scope 1 | Émissions directes | Groupes électrogènes, fuites de fluides frigorigènes |
| Scope 2 | Électricité achetée | Alimentation des serveurs, climatisation |
| Scope 3 | Émissions indirectes de la chaîne de valeur | Fabrication des serveurs, construction des datacenters, transport |

### Exemple simplifié de calcul

Supposons qu'une infrastructure consomme 1 000 kWh par mois avec une intensité carbone de 50 gCO₂e/kWh.

```text
Émissions = consommation électrique × facteur d'émission

          = 1 000 × 50
          = 50 000 gCO₂e
          = 50 kgCO₂e
```

Ce calcul couvre uniquement la composante électrique de cet exemple.

**Point important pour un audit client** — Les émissions des trois scopes du fournisseur attribuées aux services consommés par le client relèvent généralement du **Scope 3 du client**, au titre des services achetés. [docs.cloud.google.com](https://docs.cloud.google.com/carbon-footprint/docs/methodology?utm_source=chatgpt.com)

## 6. Market-based et Location-based

Il faut absolument comprendre ces deux méthodes lorsqu'on exploite un rapport carbone.

| Méthode | Signification |
|---|---|
| **Location-based (LBM)** | Calcul selon l'intensité carbone du réseau électrique de la zone géographique |
| **Market-based (MBM)** | Calcul tenant compte des contrats d'approvisionnement électrique et des certificats énergétiques du fournisseur |

Exemple fictif pour une même infrastructure :

| Méthode | Émissions mensuelles |
|---|---:|
| Location-based | 850 kgCO₂e |
| Market-based | 120 kgCO₂e |

La consommation électrique physique peut être identique dans les deux cas. C'est la méthode de comptabilisation qui change. [docs.cloud.google.com](https://docs.cloud.google.com/carbon-footprint/docs/view-carbon-data?hl=fr\&utm_source=chatgpt.com)

Pour une démarche d'optimisation technique, je recommande de suivre prioritairement le **Location-based** lorsqu'il est disponible, tout en conservant les deux indicateurs pour le reporting.

## 7. Comment exploiter ces outils dans une mission Green IT ?

Je procéderais en cinq étapes.

```mermaid
flowchart TD
    A[Collecte des rapports carbone] --> B[Consolidation des données]
    B --> C[Identification des services les plus émetteurs]
    C --> D[Analyse technique et plan d'action]
    D --> E[Suivi mensuel des résultats]
    E --> B
```

### Exemple de plan d'action chez un client

| Constat | Action recommandée |
|---|---|
| VM de développement allumées 24h/24 | Programmer leur extinction |
| VM surdimensionnées | Réduire les capacités CPU et RAM |
| Volumes de stockage inutilisés | Supprimer après validation |
| Sauvegardes conservées indéfiniment | Définir une politique de rétention |
| Région fortement carbonée | Étudier une région moins carbonée |
| Cluster Kubernetes sous-utilisé | Mettre en place l'autoscaling |
| Bases de données surdimensionnées | Adapter les ressources à la charge |

### Indicateurs de pilotage à présenter au client

| KPI | Unité |
|---|---|
| Empreinte carbone mensuelle | kgCO₂e/mois |
| Empreinte carbone annuelle | tCO₂e/an |
| Empreinte par utilisateur | gCO₂e/utilisateur |
| Empreinte par transaction | gCO₂e/transaction |
| Empreinte par application | kgCO₂e/application |
| Réduction des émissions | % |
| Économies financières | €/mois |

## 8. Les limites de ces outils

Ces outils ont néanmoins plusieurs limites :

- Les émissions sont estimées.
- Les données sont disponibles avec un décalage.
- Les méthodologies diffèrent entre fournisseurs.
- La couverture des services peut être incomplète.
- L'attribution carbone à une application ou à un microservice nécessite parfois des calculs complémentaires.
- Les données de consommation électrique brute en kWh ne sont pas systématiquement accessibles.

**Pour une mission d'audit numérique responsable complète**, je recommande de croiser ces rapports avec les données de facturation, les métriques de supervision (CPU, RAM, stockage, réseau) et l'inventaire des ressources.

C'est cette combinaison qui permet de mettre en place une véritable démarche **FinOps + GreenOps**, associant réduction des coûts et réduction de l'impact environnemental.