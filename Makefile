.PHONY: init pipeline status test api mcp seed
init:      ; python -m career_helper.cli init
seed:      ; python -m career_helper.cli init
pipeline:  ; python -m career_helper.cli pipeline --channel mock --outreach headhunter --threshold 65
status:    ; python -m career_helper.cli status
actions:   ; python -m career_helper.cli actions
test:      ; python -m unittest discover -s tests -v
api:       ; uvicorn career_helper.api.server:app --host 0.0.0.0 --port 8080
mcp:       ; python -m career_helper.mcp.server
poster:    ; python scripts/make_poster.py
