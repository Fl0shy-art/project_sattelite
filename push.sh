#!/usr/bin/env bash
set -euo pipefail

# Vérification du dépôt et déplacement à sa racine.
repo_root="$(git rev-parse --show-toplevel 2>/dev/null)" || {
  echo "Erreur : lance ce script depuis un dépôt Git."
  exit 1
}
# Vérification de la branche courante et de sa destination distante.
cd "$repo_root"

if [[ ! -r /dev/tty ]]; then
  echo "Erreur : lance ce script depuis un terminal interactif." >&2
  exit 1
fi

branch="$(git branch --show-current)"
if [[ -z "$branch" ]]; then
  echo "Erreur : aucun nom de branche (HEAD détachée)."
  exit 1
fi

upstream="$(git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null || true)"
remote="$(git config --get "branch.$branch.remote" || true)"
merge_ref="$(git config --get "branch.$branch.merge" || true)"
if [[ -z "$upstream" || -z "$remote" || -z "$merge_ref" ]]; then
  echo "Erreur : la branche '$branch' n'a pas de branche distante configurée."
  echo "Configure d'abord un upstream avec : git push --set-upstream <remote> HEAD:<branche-distante>"
  exit 1
fi

# Affichage du contexte Git avant toute opération.
remote_branch="${merge_ref#refs/heads/}"
echo "Branche locale : $branch"
echo "Destination : $remote/$remote_branch"
git status --short --branch

# Si des modifications existent, demander confirmation avant tests et commit.
if [[ -n "$(git status --porcelain)" ]]; then
  read -r -p "Lancer les tests, préparer et commiter ces changements ? [y/N] " confirmation </dev/tty
  case "$confirmation" in
    y|Y|yes|YES)
      if [[ -x "$repo_root/.venv/bin/python" ]]; then
        "$repo_root/.venv/bin/python" -m unittest discover -s tests -v
      else
        python3 -m unittest discover -s tests -v
      fi

      git diff --check
      git add -A
      git diff --cached --check
      echo "Changements qui seront commités :"
      git --no-pager diff --cached --stat

      read -r -p "Quel message veux-tu utiliser pour le commit ? [Mise à jour du projet] : " commit_message </dev/tty
      commit_message="${commit_message:-Mise à jour du projet}"
      git commit \
        -m "$commit_message" \
        -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
      ;;
    *)
      echo "Opération annulée."
      exit 0
      ;;
  esac
else
  echo "Aucun changement local à commiter."
fi

# Déterminer s'il reste des commits à envoyer, puis demander confirmation.
commits_to_push="$(git rev-list --count "$upstream..HEAD")"
if [[ "$commits_to_push" -eq 0 ]]; then
  echo "Aucun commit à envoyer."
  exit 0
fi

echo "Commits à envoyer :"
git --no-pager log --oneline "$upstream..HEAD"
read -r -p "Envoyer ces commits vers $remote/$remote_branch ? [y/N] " confirmation </dev/tty
case "$confirmation" in
  y|Y|yes|YES)
    git push "$remote" "HEAD:$merge_ref"
    echo "Push terminé."
    ;;
  *)
    echo "Commit conservé localement ; push annulé."
    ;;
esac
