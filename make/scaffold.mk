# AI-GENERATED. Built after the project, only to try schema changes, queries and writes
# quickly while mirroring the project's own patterns. The project itself never used it:
# it is an extra that makes the repository feel like the scaffolding of Laravel and other
# frameworks (make new, make map, make new-undo).

.PHONY: new new-undo map new-read new-write new-column new-list new-table

##@ New operations: the skeleton in every file, so only the SQL, the pipeline and the writes are left

new: ##! Interactive, with menus: add a query, a write, CSV columns or a list; shows the tables and how they link
	@uv run python scripts/scaffold_wizard.py

new-undo: ##! Puts back every file the last make new (or new-*) changed
	@python3 -I scripts/scaffold.py undo

map: ##! The tables, their columns and foreign keys, and the MongoDB documents; TABLES="ratings movies" or JOIN="ratings genres"
	@uv run python scripts/schema_map.py $(TABLES) $(if $(JOIN),--path $(JOIN))

new-read: ##! A new read in both databases, timed and compared: OP=R11 NAME=languages, then GROUP=language AGG="movies=count" [FROM= FILTER= ORDER= LIMIT=] or FIELDS="language: str" [PARAMS= PLANNED= ON=]; DRY=1 only lists
	uv run python scripts/scaffold.py $(if $(DRY),--dry-run) read "$(OP)" "$(NAME)" \
		$(if $(SELECT),--select "$(SELECT)") $(if $(WHERE),--where "$(WHERE)") $(if $(MEASURES),--measures "$(MEASURES)") \
		$(if $(GROUP),--group "$(GROUP)" --agg "$(AGG)") $(if $(FROM),--from "$(FROM)") \
		$(if $(FILTER),--filter "$(FILTER)") $(if $(ORDER),--order "$(ORDER)") $(if $(LIMIT),--limit "$(LIMIT)") \
		$(if $(FIELDS),--fields "$(FIELDS)") $(if $(PARAMS),--params "$(PARAMS)") $(if $(PLANNED),--planned "$(PLANNED)") \
		$(if $(DTO),--dto "$(DTO)") $(if $(ON),--collection "$(ON)")

new-write: ##! A new write in both databases, in a transaction: NAME=move_user PARAMS="user_id: UserId, location: GeoPoint" [DRY=1]
	python3 -I scripts/scaffold.py $(if $(DRY),--dry-run) write "$(NAME)" $(if $(PARAMS),--params "$(PARAMS)")

new-column: ##! A new movie column in both databases, in the ETL and in verify: NAME=profit TYPE=int [EXPR='movies["revenue"] - movies["budget"]'] [EDIT=1 changes the type] [DRY=1]; then make rebuild
	python3 -I scripts/scaffold.py $(if $(DRY),--dry-run) column "$(NAME)" --type "$(TYPE)" \
		$(if $(EXPR),--expr '$(EXPR)') $(if $(EDIT),--edit)
	$(if $(DRY),,$(MAKE) schemas)

new-list: ##! A TMDB list of each movie (a table and a link table in MySQL, an array in MongoDB): NAME=countries or NAME=languages [DRY=1]; then make rebuild
	python3 -I scripts/scaffold.py $(if $(DRY),--dry-run) list "$(NAME)" \
		$(if $(SOURCE),--source "$(SOURCE)") $(if $(KEY),--key "$(KEY)") $(if $(ID),--id "$(ID)")
	$(if $(DRY),,$(MAKE) schemas)

new-table: ##! A new table of movie values from the CSV: NAME=movie_details COLUMNS="video:bool, homepage:str" [MONGO=embed|collection] [DRY=1]; then make rebuild
	python3 -I scripts/scaffold.py $(if $(DRY),--dry-run) table "$(NAME)" --columns "$(COLUMNS)" $(if $(MONGO),--mongo "$(MONGO)")
	$(if $(DRY),,$(MAKE) schemas)
