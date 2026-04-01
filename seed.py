from app import create_app, db
from app.models import User, Donor, Hospital


def run():
    app = create_app()
    with app.app_context():
        # Admin user
        if not User.query.filter_by(email='admin@example.com').first():
            admin = User(email='admin@example.com', full_name='Admin User', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)

        # Staff users
        if not User.query.filter_by(email='tech@example.com').first():
            tech = User(email='tech@example.com', full_name='Tech User', role='technician')
            tech.set_password('tech123')
            db.session.add(tech)
        if not User.query.filter_by(email='inventory@example.com').first():
            inv = User(email='inventory@example.com', full_name='Inventory User', role='inventory')
            inv.set_password('inventory123')
            db.session.add(inv)
        if not User.query.filter_by(email='hospital@example.com').first():
            hosp_user = User(email='hospital@example.com', full_name='Hospital User', role='hospital')
            hosp_user.set_password('hospital123')
            db.session.add(hosp_user)

        # Donors
        if Donor.query.count() == 0:
            db.session.add(Donor(full_name='John Doe', blood_group='O+', phone='9999999999', email='john@example.com'))
            db.session.add(Donor(full_name='Jane Smith', blood_group='A-', phone='8888888888', email='jane@example.com'))

        # Hospitals
        if Hospital.query.count() == 0:
            db.session.add(Hospital(name='City Hospital', city='Bengaluru', contact_person='Dr. Rao', contact_phone='7777777777'))
            db.session.add(Hospital(name='Green Valley Clinic', city='Bengaluru', contact_person='Dr. Iyer', contact_phone='6666666666'))

        db.session.commit()
        print('Seeding completed.')


if __name__ == '__main__':
    run()





