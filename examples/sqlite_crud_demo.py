from __future__ import annotations

import tempfile
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, create_schema
from app.db.models import DeviceRow
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        db_path = Path(directory) / "crud-demo.db"
        engine = create_engine(
            "sqlite:///{}".format(db_path),
            connect_args={"check_same_thread": False},
        )
        try:
            create_schema(engine)
            factory = sessionmaker(bind=engine, expire_on_commit=False)
            with factory.begin() as session:
                repository = SQLAlchemyDeviceRepository(session)
                repository.add_device(
                    DeviceCreate(
                        device_id="DEMO-CRUD-1",
                        name="CRUD Demo Device",
                        device_type="server",
                        ip_address="192.168.50.10",
                        status="online",
                    )
                )
            print("Create: inserted DEMO-CRUD-1")

            with factory() as session:
                repository = SQLAlchemyDeviceRepository(session)
                print("Read: {}".format(repository.get_device("DEMO-CRUD-1")))
                row = session.get(DeviceRow, "DEMO-CRUD-1")
                row.status = "offline"
                session.commit()
            print("Update: changed DEMO-CRUD-1 to offline")

            with factory.begin() as session:
                row = session.get(DeviceRow, "DEMO-CRUD-1")
                session.delete(row)
            print("Delete: removed DEMO-CRUD-1 from the temporary database")
        finally:
            Base.metadata.drop_all(bind=engine)
            engine.dispose()


if __name__ == "__main__":
    main()
