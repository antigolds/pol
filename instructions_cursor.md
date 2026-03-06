# Contexte

Ce repo est une appli web basée sur NiceGui.

C'est une appli avec 3 types de page :
- / : affiche la liste des condamnations des élus, sous forme d'un graphe hémicycle et de liste paginée, avec filtres et tout.
- une page par politicien : statique, affichant un résumé et ses  condamndations
- une page par parti : un peu comme Home "/" : mais pré filrté sur ce parti
- une page à propos

J'espère beaucoup de traffic (plusieurs centaines de personnes simultanées).
Les perfs de base étaient pas terribles (300ms par page) : peu scalable.

Du coup j'ai importé NiceGui comme sous module et fait des modifs pour une gestion de cache.
L'idée est d'ajouter une option à la fonction page(cache=True) pour que la sortie soit mise en cache.

Ca fonctionne uniquement si le rendu est déterministe et ne dépend que de la requète (voire des headers): pas de random, pas de rendu dépendant du 'time', pas de rendu dépendant d'un utilisateur.

Je t'invite à vérifier l'historique du sous module et de faire des diffs pour voir mes modifs :
- J'ai rendu la génération des listener-ids déterministe. 
- Je mets en cache la HtmlResponse : si j'ai un cache hit, je modifie le client Id en conséquence avant de le renvoyer
- Pour les pages cachées, l'état coté serveur (Client pour nicegui) est initialement vide (lazy). 
Lors de la réception de la première interaction (_on_event) on rappele la fonction 'func' wrappée et on initialise ainsi l'état coté serveur.
- J'ai rajouté une fonctionalité extra_params : Dict[func(Request)] pour rajouter des élement à la clef venant des headers (genre is_mobile pour mon appli)

Du coup on gange beaucoup :
- pour les pages purement statiques (pas d'interaction)
- si utilisateur consulte la page sans change les filtres / jouer avec (pas de event) (genre les bots)

# Problème / demande 

C'est pas mal, je passe de 300ms à 10/20ms, mais c'est pas suffisant, je veux aller plus loin.
Je veux faire en sorte que la sortie soit reverse-proxy-cache-friendly (nginx) : Plus de no-cache, et même pas d'accès à l'app python dans la plupart des cas.

Pour ça, il faut :
- Enlever complètement le client-id du payload
- Ne pas génerer du tout de Client() en cas de cache hit
- Enlever le http Header no-cache
- mettre le client id dans un Http header / cookie jetable qui expire tout de suite (un par tab quoi)
- Si c'est une page avec cache=True : mettre client_id="UUID", auquel cas c'est le client qui génerera seul son id
- Rendre le tout encore plus lazy : pour l'instant le handshake est fait dès la réception de la page (initialisation des socket, cf nicegui.js). il faudrait en fait attendre le premier événement.
- Coté serveur, le lazy load de du Client (appel de la fonction wrapped) ne se fait plus au _on_event mais au on_hanshake
- Il faut que le client renvoie de manière certaine le contexte pendant le handshake (referer_url mais manuellement) : Parce que coté serveur, pour initializer correctement le Client, il faut populer le contexte Starlette / résoudre le path et ajouter les arguments à la wrapped fonction comme si on venait de la requette get.

Si cache=False : 
- On initialize tout de suite un vrai Client propre à la requete
- On garde le méchanisme de ClientId en tant que cookie jetable
- On met le Header no-cache
- Coté client/javascript on fait le handshake tout de suite comme avant

# Contraintes / conseils
- Ne modifie pas mon appli elle même, mais uniquement le test minimaliste test_app.py et le sous module nicegui.
- Utilise l'env python .venv
- Teste ton implémentation coté serveur avec CURL ou équivalent en lançant test_app.py
- Pour tester la partie javascript, peut être que tu peux utiliser sélenium ou un truc dans le genre. Je sais pas trop.








