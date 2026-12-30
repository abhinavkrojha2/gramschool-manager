from datetime import date

from django.core.management.base import BaseCommand

from apps.students.models import SchoolClass, Student


class Command(BaseCommand):
    help = 'Seed Classes 1-8 and dummy student data for U S Public School.'

    def handle(self, *args, **options):
        hindi_numerals = ['१', '२', '३', '४', '५', '६', '७', '८']
        classes = []
        for num in range(1, 9):
            cls, _ = SchoolClass.objects.get_or_create(
                number=num,
                defaults={
                    'name_en': f'Class {num}',
                    'name_hi': f'कक्षा {hindi_numerals[num - 1]}',
                },
            )
            classes.append(cls)
        self.stdout.write(self.style.SUCCESS('Classes 1 to 8 ready.'))

        dummy_names = [
            ('Aarav Kumar', 'Ramesh Yadav', 'Sita Devi', 'M'),
            ('Ananya Kumari', 'Mahesh Prasad', 'Geeta Devi', 'F'),
            ('Rohan Singh', 'Suresh Singh', 'Kavita Devi', 'M'),
            ('Priya Kumari', 'Dinesh Thakur', 'Meena Devi', 'F'),
            ('Aditya Verma', 'Rajesh Verma', 'Sunita Devi', 'M'),
            ('Neha Kumari', 'Vinod Sah', 'Rekha Devi', 'F'),
            ('Vikash Kumar', 'Naresh Paswan', 'Anita Devi', 'M'),
            ('Kajal Kumari', 'Santosh Kumar', 'Poonam Devi', 'F'),
            ('Aman Kumar', 'Manoj Tiwari', 'Usha Devi', 'M'),
            ('Ritu Kumari', 'Ashok Mishra', 'Mamta Devi', 'F'),
            ('Saurabh Kumar', 'Pramod Patel', 'Shobha Devi', 'M'),
            ('Komal Kumari', 'Harish Chandra', 'Babita Devi', 'F'),
            ('Nikhil Kumar', 'Birendra Rai', 'Kiran Devi', 'M'),
            ('Pooja Kumari', 'Mukesh Gupta', 'Renu Devi', 'F'),
            ('Deepak Kumar', 'Sanjay Mahto', 'Sarita Devi', 'M'),
            ('Soni Kumari', 'Kamlesh Ram', 'Lakshmi Devi', 'F'),
            ('Harsh Kumar', 'Rakesh Pandey', 'Nitu Devi', 'M'),
            ('Muskan Kumari', 'Md. Iqbal', 'Rukhsana Khatoon', 'F'),
            ('Ravi Kumar', 'Dilip Sharma', 'Savita Devi', 'M'),
            ('Khushi Kumari', 'Ajay Singh', 'Priyanka Devi', 'F'),
            ('Manish Kumar', 'Umesh Das', 'Kalyani Devi', 'M'),
            ('Shreya Kumari', 'Pankaj Jha', 'Asha Devi', 'F'),
            ('Kunal Kumar', 'Arvind Choudhary', 'Manju Devi', 'M'),
            ('Nandini Kumari', 'Subhash Mandal', 'Suman Devi', 'F'),
        ]

        created_count = 0
        idx = 0
        for cls in classes:
            for roll in range(1, 4):
                full_name, father, mother, gender = dummy_names[idx]
                idx += 1
                adm_no = f'USPS-2026-{idx:03d}'
                _, created = Student.objects.get_or_create(
                    admission_number=adm_no,
                    defaults={
                        'roll_number': roll,
                        'full_name': full_name,
                        'father_name': father,
                        'mother_name': mother,
                        'gender': gender,
                        'date_of_birth': date(2020 - cls.number, (idx % 12) + 1, (idx % 25) + 1),
                        'school_class': cls,
                        'phone': f'980100{idx:04d}',
                        'address': 'Village Mangalpur Gudaria, Block Nautan, West Champaran',
                        'academic_year': '2026-27',
                        'is_active': True,
                    },
                )
                if created:
                    created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f'Dummy students seeded: {created_count} created (total {Student.objects.count()}).')
        )
