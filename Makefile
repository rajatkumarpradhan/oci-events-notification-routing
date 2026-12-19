.PHONY: test audit fmt tf-init tf-test

test:
	python3 -m unittest discover -s tests -v

audit:
	python3 -m eventroute.cli samples/routing.json

fmt:
	cd terraform/environments/dev && terraform fmt -check -recursive ../..

tf-init:
	cd terraform/environments/dev && terraform init -backend=false -input=false

tf-test: tf-init
	cd terraform/environments/dev && terraform test
