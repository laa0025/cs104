"""CS104 Capstone Project: Vehicle Fuel Economy Analyzer."""

import csv
import math
import urllib.request
import urllib.error
from pathlib import Path

# Use the script's folder in Terminal/VS Code and the working folder in Colab.
folder = Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
raw_file = folder / 'vehicles.csv'
trimmed_file = folder / 'trimmed_vehicles.csv'
url = 'https://www.fueleconomy.gov/feg/epadata/vehicles.csv'

headers = [
    'id', 'year', 'make', 'model', 'cylinders', 'VClass',
    'city08', 'highway08', 'comb08', 'fuelType', 'atvType',
    'co2', 'displ', 'trany', 'drive'
]


def check_csv(file_path, reader):
    """Check the file extension and make sure the CSV has the needed columns."""
    if file_path.suffix.lower() != '.csv':
        raise ValueError('The input file must be a CSV file.')
    if not reader.fieldnames or not all(name in reader.fieldnames for name in headers):
        raise ValueError(f'{file_path.name} is missing required CSV columns.')


def download_dataset():
    """Download the official data if a local copy is not available."""
    print('Downloading vehicles.csv from fueleconomy.gov...')
    temporary_file = raw_file.with_suffix('.tmp')
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            with open(temporary_file, 'wb') as file:
                while True:
                    data = response.read(65536)
                    if not data:
                        break
                    file.write(data)
        # Check the header before saving the downloaded file as vehicles.csv.
        with open(temporary_file, 'r', newline='', encoding='utf-8-sig') as file:
            check_csv(raw_file, csv.DictReader(file))
        temporary_file.replace(raw_file)
    finally:
        if temporary_file.exists():
            temporary_file.unlink()
    print('Download complete!')


def trim_vehicle_data():
    """Read the raw CSV and write only the 15 selected fields."""
    temporary_file = trimmed_file.with_suffix('.tmp')
    try:
        with open(raw_file, 'r', newline='', encoding='utf-8-sig') as infile:
            reader = csv.DictReader(infile)
            check_csv(raw_file, reader)
            with open(temporary_file, 'w', newline='', encoding='utf-8') as outfile:
                writer = csv.DictWriter(outfile, fieldnames=headers)
                writer.writeheader()
                for row in reader:
                    writer.writerow({name: row.get(name, '') for name in headers})
        temporary_file.replace(trimmed_file)
    finally:
        if temporary_file.exists():
            temporary_file.unlink()


def optional_number(value, converter):
    """Convert an optional numeric field; keep missing values as None."""
    try:
        number = converter(value)
        if math.isfinite(number) and number >= 0:
            return number
    except (ValueError, TypeError, OverflowError):
        pass
    return None


def load_vehicle_data():
    """Return a dictionary of years, each containing a list of vehicle dictionaries."""
    vehicles = {}
    skipped = 0
    with open(trimmed_file, 'r', newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        check_csv(trimmed_file, reader)
        for row in reader:
            # Follow the professor's suggested Regular/Premium gasoline filter.
            # This keeps electric MPGe and alternative-fuel values out of the MPG analysis.
            if (row.get('fuelType') or '').strip().lower() not in ('regular', 'premium'):
                continue

            try:
                row['year'] = int(row['year'])
                row['city08'] = float(row['city08'])
                row['highway08'] = float(row['highway08'])
                row['comb08'] = float(row['comb08'])
                row['make'] = (row['make'] or '').strip()
                row['model'] = (row['model'] or '').strip()
                row['fuelType'] = row['fuelType'].strip()
                mpg_values = [row['city08'], row['highway08'], row['comb08']]
                if (row['year'] <= 0 or not row['make'] or not row['model'] or
                        not all(math.isfinite(mpg) and mpg > 0 for mpg in mpg_values)):
                    raise ValueError('Invalid year, model, or MPG.')
            except (ValueError, TypeError):
                skipped += 1
                continue

            # Older vehicles can have missing emissions or engine data.
            row['id'] = optional_number(row['id'], int)
            row['cylinders'] = optional_number(row['cylinders'], int)
            row['co2'] = optional_number(row['co2'], float)
            row['displ'] = optional_number(row['displ'], float)

            year = row['year']
            if year not in vehicles:
                vehicles[year] = []
            vehicles[year].append(row)

    if skipped:
        print(f'Skipped {skipped} gasoline records with invalid required data.')
    return vehicles


def filter_by_year(vehicles, year):
    """Return the list of vehicles for the requested year."""
    return vehicles.get(year, [])


def filter_by_maker(vehicles, maker):
    """Find all matching vehicles, ignoring capitalization."""
    return [car for car in vehicles if car['make'].lower() == maker.strip().lower()]


def list_manufacturers(vehicles):
    """Return the available manufacturers in alphabetical order."""
    return sorted({car['make'] for car in vehicles}, key=str.lower)


def show_vehicle_count(vehicles, year):
    """Show both dataset records and distinct make/model names."""
    models = {(car['make'].lower(), car['model'].lower()) for car in vehicles}
    print(f'\nVehicle models for {year}: {len(models)}')
    print(f'Total vehicle records (configurations): {len(vehicles)}')
    print(f'Total manufacturers: {len(list_manufacturers(vehicles))}')
    print('Manufacturers:', ', '.join(list_manufacturers(vehicles)))


def compute_avg_mpg(vehicles):
    """Calculate the arithmetic mean of city and highway MPG by record."""
    if not vehicles:
        return None
    avg_city = sum(car['city08'] for car in vehicles) / len(vehicles)
    avg_highway = sum(car['highway08'] for car in vehicles) / len(vehicles)
    return avg_city, avg_highway


def top5_most_efficient(vehicles):
    """Return up to five records with the highest EPA combined MPG."""
    return sorted(vehicles, key=lambda car: car['comb08'], reverse=True)[:5]


def bottom5_least_efficient(vehicles):
    """Return up to five records with the lowest EPA combined MPG."""
    return sorted(vehicles, key=lambda car: car['comb08'])[:5]


def show_vehicles(vehicles):
    """Display vehicle names, MPG and configuration information."""
    if not vehicles:
        print('No vehicles found.')
        return
    for number, car in enumerate(vehicles, start=1):
        print(f'{number:>3}. {car["year"]} {car["make"]} {car["model"]}')
        print(f'     City: {car["city08"]:g} MPG | Highway: {car["highway08"]:g} MPG | '
              f'Combined: {car["comb08"]:g} MPG')
        print(f'     {car["trany"] or "Unknown transmission"} | '
              f'{car["drive"] or "Unknown drive"} | ID: {car["id"]}')


def display_menu():
    """Display the main menu from the project instructions."""
    print('\n1. View total vehicle count')
    print('2. View fuel efficiency statistics')
    print('3. Search vehicles by manufacturer')
    print('4. Done for this year / Exit')


def efficiency_menu(vehicles):
    """Handle the three required fuel efficiency calculations."""
    while True:
        print('\n1. Average MPG for city and highway')
        print('2. Top 5 most fuel-efficient vehicles')
        print('3. Bottom 5 least fuel-efficient vehicles')
        print('4. Return to main menu')
        choice = input('Choose an option (1-4): ').strip()
        if choice == '1':
            averages = compute_avg_mpg(vehicles)
            if averages is None:
                print('No vehicles found.')
            else:
                print(f'Average city MPG: {averages[0]:.2f}')
                print(f'Average highway MPG: {averages[1]:.2f}')
            return
        elif choice == '2':
            print('\nTop 5 most fuel-efficient vehicles (combined MPG):')
            show_vehicles(top5_most_efficient(vehicles))
            return
        elif choice == '3':
            print('\nBottom 5 least fuel-efficient vehicles (combined MPG):')
            show_vehicles(bottom5_least_efficient(vehicles))
            return
        elif choice == '4':
            return
        else:
            print('Invalid option. Choose 1, 2, 3, or 4.')


def search_manufacturer(vehicles):
    """Show manufacturers and allow another try after an invalid name."""
    print('\nAvailable manufacturers:', ', '.join(list_manufacturers(vehicles)))
    while True:
        maker = input('Enter manufacturer name (or press Enter to go back): ').strip()
        if not maker:
            return
        matches = filter_by_maker(vehicles, maker)
        if matches:
            print(f'\nFound {len(matches)} vehicle records for {matches[0]["make"]}:')
            show_vehicles(sorted(matches, key=lambda car: car['model'].lower()))
            return
        print('Manufacturer not found for this year. Please try again.')


def main():
    """Prepare the dataset once, then run the interactive year and menu loops."""
    try:
        # A valid trimmed file can also be used without internet or the raw file.
        if not raw_file.exists() and not trimmed_file.exists():
            download_dataset()
        if raw_file.exists():
            if not raw_file.is_file():
                raise ValueError('vehicles.csv must be a file, not a folder.')
            with open(raw_file, 'r', newline='', encoding='utf-8-sig') as file:
                check_csv(raw_file, csv.DictReader(file))
            if (not trimmed_file.exists() or
                    raw_file.stat().st_mtime > trimmed_file.stat().st_mtime):
                trim_vehicle_data()
        # If the trimmed CSV is invalid, report it rather than silently using bad data.
        vehicles = load_vehicle_data()
    except (OSError, urllib.error.URLError, ValueError, csv.Error) as error:
        print('Could not prepare the vehicle dataset:', error)
        print('Place a valid vehicles.csv in:', folder)
        print('Dataset download:', url)
        return

    if not vehicles:
        print('No valid Regular or Premium gasoline vehicle records were found.')
        return

    years = sorted(vehicles)
    print('\nCS104 Vehicle Fuel Economy Analyzer')
    print('Fuel filter: Regular and Premium gasoline only.')
    print('Statistics use individual EPA vehicle configurations.')
    print('Total vehicle records in loaded dataset:', sum(len(cars) for cars in vehicles.values()))
    print(f'Years available: {years[0]} to {years[-1]}')
    print('Available model years:', ', '.join(str(year) for year in years))

    while True:
        year_text = input('\nWhich year are you interested in: ').strip()
        try:
            year = int(year_text)
        except ValueError:
            print('Please enter a valid year, such as 2023.')
            continue
        selected = filter_by_year(vehicles, year)
        if not selected:
            print(f'No vehicles found for {year}. Choose an available year.')
            continue

        show_vehicle_count(selected, year)
        while True:
            display_menu()
            choice = input('Choose an option (1-4): ').strip()
            if choice == '1':
                show_vehicle_count(selected, year)
            elif choice == '2':
                efficiency_menu(selected)
            elif choice == '3':
                search_manufacturer(selected)
            elif choice == '4':
                break
            else:
                print('Invalid option. Choose 1, 2, 3, or 4.')

        # Finish this year without restarting the program.
        while True:
            again = input('Would you like to view another year? (y/n): ').strip().lower()
            if again in ('y', 'yes', 'n', 'no'):
                break
            print('Please enter y or n.')
        if again in ('n', 'no'):
            print('Goodbye!')
            return


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print('\nProgram stopped.')
