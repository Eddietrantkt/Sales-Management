import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BusinessRuleError, NotFoundError
from app.models.dealer_contact import DealerContact
from app.repositories.dealer_repository import DealerContactRepository, DealerRepository
from app.schemas.contacts import ContactCreate, ContactUpdate
from app.services.utils import raise_integrity_conflict


class DealerContactService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.dealers = DealerRepository(session)
        self.contacts = DealerContactRepository(session)

    async def _get_dealer(self, dealer_id: uuid.UUID, *, for_update: bool = False):
        dealer = await self.dealers.get(dealer_id, for_update=for_update)
        if dealer is None:
            raise NotFoundError("Dealer", dealer_id)
        return dealer

    async def create(self, dealer_id: uuid.UUID, payload: ContactCreate) -> DealerContact:
        try:
            async with self.session.begin():
                await self._get_dealer(dealer_id, for_update=True)
                if payload.is_primary:
                    await self.contacts.clear_active_primary(dealer_id)
                contact = await self.contacts.add(
                    DealerContact(dealer_id=dealer_id, **payload.model_dump())
                )
                await self.session.flush()
                await self.session.refresh(contact)
            return contact
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def list_by_dealer(self, dealer_id: uuid.UUID) -> list[DealerContact]:
        await self._get_dealer(dealer_id)
        return await self.contacts.list_by_dealer(dealer_id)

    async def update(
        self, dealer_id: uuid.UUID, contact_id: uuid.UUID, payload: ContactUpdate
    ) -> DealerContact:
        try:
            async with self.session.begin():
                contact = await self.contacts.get(dealer_id, contact_id, for_update=True)
                if contact is None:
                    raise NotFoundError("DealerContact", contact_id)
                changes = payload.model_dump(exclude_unset=True)
                email = changes.get("email", contact.email)
                phone = changes.get("phone", contact.phone)
                if not email and not phone:
                    raise BusinessRuleError("Dealer contact requires email or phone")
                for field, value in changes.items():
                    setattr(contact, field, value)
                await self.session.flush()
                await self.session.refresh(contact)
            return contact
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def set_primary(self, dealer_id: uuid.UUID, contact_id: uuid.UUID) -> DealerContact:
        try:
            async with self.session.begin():
                await self._get_dealer(dealer_id, for_update=True)
                contact = await self.contacts.get(dealer_id, contact_id, for_update=True)
                if contact is None:
                    raise NotFoundError("DealerContact", contact_id)
                if contact.status != "active":
                    raise BusinessRuleError("Inactive contact cannot be primary")
                await self.contacts.clear_active_primary(dealer_id)
                contact.is_primary = True
                await self.session.flush()
                await self.session.refresh(contact)
            return contact
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def deactivate(self, dealer_id: uuid.UUID, contact_id: uuid.UUID) -> DealerContact:
        try:
            async with self.session.begin():
                dealer = await self._get_dealer(dealer_id, for_update=True)
                contact = await self.contacts.get(dealer_id, contact_id, for_update=True)
                if contact is None:
                    raise NotFoundError("DealerContact", contact_id)
                if contact.is_primary and contact.status == "active" and dealer.status == "active":
                    raise BusinessRuleError(
                        "Set another primary contact before deactivating this contact"
                    )
                contact.status = "inactive"
                contact.is_primary = False
                await self.session.flush()
                await self.session.refresh(contact)
            return contact
        except IntegrityError as exc:
            raise_integrity_conflict(exc)
