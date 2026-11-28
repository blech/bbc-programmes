jq '[.[].specialist_subjects] | flatten | sort | unique' mastermind/subjects.json
