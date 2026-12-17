from extensions import db
from modules.admin.profile.model import Profile, SocialLink


class ProfileRepository:
    """Data access layer for Profile and SocialLink entities."""

    def get_profile(self) -> Profile | None:
        return db.session.execute(db.select(Profile).limit(1)).scalar_one_or_none()

    def create_profile(self, profile: Profile) -> Profile:
        db.session.add(profile)
        db.session.commit()
        return profile

    def save_profile(self, profile: Profile) -> Profile:
        db.session.commit()
        return profile

    def list_social_links(self) -> list[SocialLink]:
        return list(
            db.session.execute(
                db.select(SocialLink).order_by(SocialLink.display_order.asc(), SocialLink.id.asc())
            ).scalars()
        )

    def get_social_link(self, link_id: int) -> SocialLink | None:
        return db.session.get(SocialLink, link_id)

    def add_social_link(self, link: SocialLink) -> SocialLink:
        db.session.add(link)
        db.session.commit()
        return link

    def update_social_link(self, link: SocialLink) -> SocialLink:
        db.session.commit()
        return link

    def delete_social_link(self, link: SocialLink) -> None:
        db.session.delete(link)
        db.session.commit()
