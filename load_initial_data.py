from django.core.management.base import BaseCommand
from GBVC_database.models import CropFarmingDataLoader

class Command(BaseCommand):
    help = 'Load initial data for crop farming models'

    def add_arguments(self, parser):
        parser.add_argument(
            '--specific',
            type=str,
            help='Load specific data type: crops, activities, inputs, pests, diseases, clients, or all',
            default='all'
        )

    def handle(self, *args, **options):
        loader = CropFarmingDataLoader()
        specific = options['specific'].lower()

        try:
            if specific == 'crops':
                loader.load_initial_crops()
                self.stdout.write(self.style.SUCCESS('Successfully loaded crops'))
            elif specific == 'activities':
                loader.load_initial_activities()
                self.stdout.write(self.style.SUCCESS('Successfully loaded activities'))
            elif specific == 'inputs':
                loader.load_initial_inputs()
                self.stdout.write(self.style.SUCCESS('Successfully loaded inputs'))
            elif specific == 'pests':
                loader.load_initial_pests()
                self.stdout.write(self.style.SUCCESS('Successfully loaded pests'))
            elif specific == 'diseases':
                loader.load_initial_diseases()
                self.stdout.write(self.style.SUCCESS('Successfully loaded diseases'))
            elif specific == 'clients':
                loader.load_initial_clients()
                self.stdout.write(self.style.SUCCESS('Successfully loaded clients'))
            elif specific == 'all':
                loader.load_all_initial_data()
                self.stdout.write(self.style.SUCCESS('Successfully loaded all initial data'))
            else:
                self.stdout.write(
                    self.style.ERROR(
                        'Invalid option. Use: crops, activities, inputs, pests, diseases, clients, or all'
                    )
                )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error loading data: {str(e)}')
            )