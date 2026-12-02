"""Users tablosunu oluşturur ve ilk ADMIN kullanıcısını ekler.

Proje ana klasöründe, sanal ortam aktifken çalıştırın:
    py -m scripts.init_db
"""

from getpass import getpass

from pydantic import ValidationError

from app.database import Base, SessionLocal, engine
from app.models.user import UserRole
from app.schemas.user import UserCreate
from app.services import user_service


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("Tablolar hazır (Users).")

    with SessionLocal() as db:
        if user_service.list_users(db):
            print("Veritabanında zaten kullanıcı var, yeni ADMIN eklenmedi.")
            return

        print("\nİlk ADMIN kullanıcısını oluşturalım.")
        full_name = input("Ad Soyad: ").strip()
        email = input("E-posta: ").strip()
        password = getpass("Şifre (en az 8 karakter, yazarken görünmez): ")

        try:
            data = UserCreate(
                full_name=full_name, email=email, password=password, role=UserRole.ADMIN
            )
        except ValidationError as exc:
            print("\nBilgiler geçersiz:")
            for err in exc.errors():
                print(f"  - {err['loc'][0]}: {err['msg']}")
            return

        user = user_service.create_user(db, data)
        print(f"\nADMIN oluşturuldu: {user.email} (id={user.user_id})")


if __name__ == "__main__":
    main()
