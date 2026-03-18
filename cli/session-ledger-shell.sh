#!/usr/bin/env bash

session_ledger_root() {
  local script_dir
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  cd "${script_dir}/.." && pwd
}

slcli() {
  local root
  root="$(session_ledger_root)"
  python3 "${root}/cli/session_ledger.py" "$@"
}

slrepo() {
  slcli repository detect "$@"
}

slregister() {
  local project_slug="${1:?usage: slregister <project-slug>}"
  shift
  if [[ $# -gt 0 && -d "$1" ]]; then
    local repo_path="$1"
    shift
    slcli repository register-current --project-slug "${project_slug}" --cwd "${repo_path}" "$@"
    return
  fi
  slcli repository register-current --project-slug "${project_slug}" "$@"
}

slstart() {
  local project_slug="${1:?usage: slstart <project-slug>}"
  shift
  if [[ $# -gt 0 && -d "$1" ]]; then
    local repo_path="$1"
    shift
    slcli session start-current --project-slug "${project_slug}" --reuse-open --cwd "${repo_path}" "$@"
    return
  fi
  slcli session start-current --project-slug "${project_slug}" --reuse-open "$@"
}

slresume() {
  local project_slug="${1:?usage: slresume <project-slug>}"
  shift
  if [[ $# -gt 0 && -d "$1" ]]; then
    local repo_path="$1"
    shift
    slcli resume --project-slug "${project_slug}" --current-repo --cwd "${repo_path}" "$@"
    return
  fi
  slcli resume --project-slug "${project_slug}" --current-repo "$@"
}

slhandoff() {
  local project_slug="${1:?usage: slhandoff <project-slug> [repo-path]}"
  shift
  if [[ $# -gt 0 && -d "$1" ]]; then
    local repo_path="$1"
    shift
    slcli handoff current --project-slug "${project_slug}" --cwd "${repo_path}" "$@"
    return
  fi
  slcli handoff current --project-slug "${project_slug}" "$@"
}

slsession() {
  local project_slug="${1:?usage: slsession <project-slug> [repo-path]}"
  shift
  if [[ $# -gt 0 && -d "$1" ]]; then
    local repo_path="$1"
    shift
    slcli session current --project-slug "${project_slug}" --cwd "${repo_path}" "$@"
    return
  fi
  slcli session current --project-slug "${project_slug}" "$@"
}

slnote() {
  local project_slug="${1:?usage: slnote <project-slug> [repo-path] --text \"...\"}"
  shift
  if [[ $# -gt 0 && -d "$1" ]]; then
    local repo_path="$1"
    shift
    slcli note current --project-slug "${project_slug}" --cwd "${repo_path}" "$@"
    return
  fi
  slcli note current --project-slug "${project_slug}" "$@"
}

slsnapshot() {
  local project_slug="${1:?usage: slsnapshot <project-slug> [repo-path]}"
  shift
  if [[ $# -gt 0 && -d "$1" ]]; then
    local repo_path="$1"
    shift
    slcli workspace snapshot-current --project-slug "${project_slug}" --cwd "${repo_path}" "$@"
    return
  fi
  slcli workspace snapshot-current --project-slug "${project_slug}" "$@"
}

slrun() {
  local session_id="${1:?usage: slrun <session-id> -- <command...>}"
  shift
  slcli command run --session-id "${session_id}" "$@"
}

slrunhere() {
  local project_slug="${1:?usage: slrunhere <project-slug> [repo-path] -- <command...>}"
  shift
  if [[ $# -gt 0 && -d "$1" ]]; then
    local repo_path="$1"
    shift
    slcli command run-current --project-slug "${project_slug}" --cwd "${repo_path}" "$@"
    return
  fi
  slcli command run-current --project-slug "${project_slug}" "$@"
}
