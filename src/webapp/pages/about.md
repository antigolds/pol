### 💡 Quoi ?

Le site [Casier Politique](/) est une base de données des condamnations des personnalités politiques, classées par année, parti et infraction.

### 😎 Qui ?

Ce site web est une initiative personnelle de [Raphaël Jolivet](https://rjo.name/).

**Contributions** :

* [@raph1](https://bsky.app/profile/raph1.eurosky.social/) : Frontend / CSS 


### ⁉️ Pourquoi ?

Ils ne sont pas *"tous"* pourris, mais bien trop le sont. 

Nous acceptons l'inacceptable. 

En attendant de jouir un jour [d'une véritable démocratie](https://www.dailymotion.com/video/x18r0ho), nous devrions exiger que l'aristocratie élective qui gouverne soit irréprochable. 

> Car enfin le trait le plus visible dans l'homme juste est de ne point vouloir du tout gouverner les autres, et de se gouverner seulement lui-même. Cela décide tout.
> 
> Autant dire que les pires gouverneront
 
**Emile Chartier**, dit **Alain**

### ⚙️ Comment ?

Le contenu de ce site est une extraction automatique de [Wikipédia](https://www.wikipedia.fr/) et [Wikidata](https://www.wikidata.org/wiki/Wikidata:Main_Page).

La liste des condamnations provient de la fusion :

- Des pages listées dans [cette catégorie wikipédia](https://fr.wikipedia.org/wiki/Cat%C3%A9gorie:Personnalit%C3%A9_politique_condamn%C3%A9e), filtrées sur les personnalités politiques françaises 
- D'une [requête SparQL sur Wikidata](https://w.wiki/HrrN)

Le contenu des pages Wikipédia est en suite récupéré :

- L'info-box est parsée pour récupérer les partis dont cette personnalité a été membre
- Les blocs de texte contenant des mots clef en lien avec une condamnation sont conservés
- Ces blocs de texte sont parsé par un LLM pour en extraire la liste et les caractéristiques des condamnations

Le code source complet est mis à disposition [sur Codeberg](https://codeberg.org/raphael-jolivet/crapulopedia)

### 🤖 Utilisation de l'IA 

Le modèle d'IA utilisé pour extraire les caractéristiques des condamnations est [Apertus Instruct](https://apertus.click/) (un modèle suisse entrainé sur des données libres de droit). 

Ce modèle a tourné via [l'API Infomaniak](https://www.infomaniak.com/fr/hebergement/ai-services/open-source-models), sur leurs serveurs hébergés en Suisse, dans un [data center basse consommation co-générateur de chaleur urbaine](https://news.infomaniak.com/infomaniak-inaugure-un-data-center-revolutionnaire-qui-revalorise-100-de-son-energie-pour-chauffer-des-batiments/).

### 📢 Réclamations

Vous avez relevé une erreur sur ce site ? Avant toute réclamation, merci de vérifier le contenu de la page Wikipédia associée.

1. Si une personnalité manque sur ce site, vérifiez que sa page wikipédia appartient à la catégorie ["Personnalité politique condamnée"](https://fr.wikipedia.org/wiki/Cat%C3%A9gorie:Personnalit%C3%A9_politique_condamn%C3%A9e) ou l'une de ses sous-catégories.

2. Si l'information est également erronée sur la page wikipédia, [vous pouvez vous-même apporter une correction](https://fr.wikipedia.org/wiki/Aide:Premiers_pas), en respectant les règles d'édition de wikipédia.

3. Si l'information présente sur ce site ne corespond pas à la page wikipédia, merci de bien vouloir me le signaler [par mail](mailto:raph@rjo.name) ou [via un ticket sur Codeberg](https://codeberg.org/raphael-jolivet/crapulopedia/issues)

### 🪪 License

Casier Politique © 2026 par Raphaël Jolivet est sous licence [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

### ⚖️ Mentions légales

Ce site est une initiative personnelle de [Raphaël Jolivet](https://rjo.name). Il est hébergé en France par [Hostinger](https://www.hostinger.com/fr).

Ce site ne collecte aucune donnée personnelle.

Les informations données sur ce site sont à titre informatif, proviennent de Wikipédia et peuvent contenir des erreurs (de source ou de transcription).  




