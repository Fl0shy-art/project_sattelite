# `push.sh`

## Rôle

Facilite l'envoi des modifications locales vers l'upstream Git configuré pour
la branche courante. Depuis la racine du dépôt, lance-le avec `./push.sh`.

## Séquence

1. Vérifie le dépôt, la branche active et son upstream.
2. Affiche l'état Git et demande si les changements locaux doivent être traités.
3. Lance les tests avec `.venv/bin/python` si disponible, sinon `python3`.
4. Vérifie les différences, prépare les changements avec `git add -A` et affiche
   le résumé du commit.
5. Demande le texte du message de commit (avec une valeur par défaut si la
   réponse est vide), ajoute le trailer de co-auteur, crée le commit puis
   affiche les commits en attente.
6. Demande une dernière confirmation avant d'envoyer explicitement
   `HEAD` vers la branche distante configurée.

Les confirmations ont `N` par défaut. Répondre `N` au premier prompt ne change
pas l'index. Répondre `N` au dernier prompt conserve le commit local sans faire
de push. Les fichiers ignorés, notamment `.venv/` et les autres éléments de
`output/`, ne sont pas ajoutés. Les PNG, le classeur Excel et le README de
l'expérience de référence dans `output/` sont suivis par Git.

Le script n'écrase pas l'historique distant et ne force pas le push. Si aucun
upstream n'est configuré, il s'arrête et indique la commande Git à effectuer.
