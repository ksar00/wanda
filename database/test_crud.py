
from borger_crud import (
    create_borger,
    read_borger,
    read_borgere,
    update_borger,
    delete_borger
)

# CREATE
borger_id = create_borger(
    "Testborger",
    "Oprettet gennem Python"
)

print("Oprettet:", read_borger(borger_id))


# READ
print("Alle borgere:", read_borgere())


# UPDATE
update_borger(
    borger_id,
    "Testborger opdateret",
    "Oplysninger ændret gennem Python"
)

print("Efter opdatering:", read_borger(borger_id))


# DELETE
delete_borger(borger_id)

print("Efter sletning:", read_borger(borger_id))
