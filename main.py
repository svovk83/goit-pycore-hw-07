from collections import UserDict
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple


class Field:
    def __init__(self, value: str):
        self.value = value

    def __str__(self) -> str:
        return str(self.value)


class Name(Field):
    pass


class Phone(Field):
    def __init__(self, value: str):
        if not (len(value) == 10 and value.isdigit()):
            raise ValueError("Phone number must be 10 digits.")
        super().__init__(value)


class Birthday(Field):
    def __init__(self, value: str):
        try:
            # Перетворення рядка на об'єкт date
            self.value = datetime.strptime(value, "%d.%m.%Y").date()
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")

    def __str__(self) -> str:
        return self.value.strftime("%d.%m.%Y")


class Record:
    def __init__(self, name: str):
        self.name = Name(name)
        self.phones: List[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, phone_number: str) -> None:
        """Adds a phone number to the contact."""
        self.phones.append(Phone(phone_number))

    def remove_phone(self, phone_number: str) -> None:
        """Removes a phone number from the contact."""
        self.phones = [p for p in self.phones if p.value != phone_number]

    def edit_phone(self, old_number: str, new_number: str) -> None:
        """Edits an existing phone number."""
        for i, phone in enumerate(self.phones):
            if phone.value == old_number:
                self.phones[i] = Phone(new_number)
                return
        raise KeyError

    def find_phone(self, phone_number: str) -> Optional[Phone]:
        """Finds a phone number object in the list."""
        for phone in self.phones:
            if phone.value == phone_number:
                return phone
        return None

    def add_birthday(self, birthday_str: str) -> None:
        """Adds a birthday to the contact."""
        self.birthday = Birthday(birthday_str)

    def __str__(self) -> str:
        phones_str = '; '.join(p.value for p in self.phones)
        res = f"Contact name: {self.name.value}, phones: {phones_str}"
        if self.birthday:
            res += f", birthday: {self.birthday}"
        return res


class AddressBook(UserDict):
    def add_record(self, record: Record) -> None:
        """Adds a record to the address book."""
        self.data[record.name.value] = record

    def find(self, name: str) -> Optional[Record]:
        """Finds a record by name."""
        return self.data.get(name)

    def delete(self, name: str) -> None:
        """Deletes a record from the address book."""
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self) -> List[Dict[str, str]]:
        """Calculates upcoming birthdays for the next 7 days, handling leap years."""
        upcoming_birthdays = []
        today = datetime.today().date()

        for record in self.data.values():
            if not record.birthday:
                continue

            bday = record.birthday.value
            try:
                # Спроба замінити рік на поточний
                bday_this_year = bday.replace(year=today.year)
            except ValueError:
                # ОБРОБКА 29.02: якщо сьогодні не високосний рік, переносимо на 01.03
                bday_this_year = bday.replace(year=today.year, month=3, day=1)

            if bday_this_year < today:
                try:
                    bday_this_year = bday_this_year.replace(year=today.year + 1)
                except ValueError:
                    bday_this_year = bday_this_year.replace(year=today.year + 1, month=3, day=1)

            if 0 <= (bday_this_year - today).days <= 7:
                congratulation_date = bday_this_year
                # Перенесення з вихідних на понеділок
                if congratulation_date.weekday() == 5:  # Субота
                    congratulation_date += timedelta(days=2)
                elif congratulation_date.weekday() == 6:  # Неділя
                    congratulation_date += timedelta(days=1)

                upcoming_birthdays.append({
                    "name": record.name.value,
                    "congratulation_date": congratulation_date.strftime("%d.%m.%Y")
                })

        return upcoming_birthdays


# --- Обробники помилок та команд ---

def input_error(func):
    """Decorator for handling common input exceptions."""
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return str(e)
        except IndexError:
            return "Enter user name and the detail (phone/birthday)."
        except KeyError:
            return "Contact not found."
    return inner


@input_error
def add_contact(args: List[str], book: AddressBook) -> str:
    """Adds or updates a contact in the book."""
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message


@input_error
def change_contact(args: List[str], book: AddressBook) -> str:
    """Changes an existing phone number."""
    name, old_phone, new_phone = args
    record = book.find(name)
    if record:
        record.edit_phone(old_phone, new_phone)
        return "Contact updated."
    raise KeyError


@input_error
def show_phone(args: List[str], book: AddressBook) -> str:
    """Shows all phone numbers for a contact."""
    name = args[0]
    record = book.find(name)
    if record:
        return f"{name}: {', '.join(p.value for p in record.phones)}"
    raise KeyError


@input_error
def add_birthday(args: List[str], book: AddressBook) -> str:
    """Adds a birthday to a contact."""
    name, birthday = args
    record = book.find(name)
    if record:
        record.add_birthday(birthday)
        return "Birthday added."
    raise KeyError


@input_error
def show_birthday(args: List[str], book: AddressBook) -> str:
    """Shows the birthday of a contact."""
    name = args[0]
    record = book.find(name)
    if record and record.birthday:
        return f"{name}'s birthday: {record.birthday}"
    elif record:
        return f"{name} has no birthday set."
    raise KeyError


@input_error
def birthdays(args: List[str], book: AddressBook) -> str:
    """Shows upcoming birthdays for the next week."""
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays in the next 7 days."
    return "\n".join([f"{u['name']}: {u['congratulation_date']}" for u in upcoming])


def parse_input(user_input: str) -> Tuple[str, List[str]]:
    """Parses user string into a command and arguments."""
    parts = user_input.split()
    if not parts:
        return "", []
    cmd = parts[0].strip().lower()
    args = parts[1:]
    return cmd, args


def main() -> None:
    """Main CLI bot loop."""
    book = AddressBook()
    print("Welcome to the assistant bot!")
    
    while True:
        user_input = input("Enter a command: ").strip()
        if not user_input:
            continue
            
        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            print("Good bye!")
            break
        elif command == "hello":
            print("How can I help you?")
        elif command == "add":
            print(add_contact(args, book))
        elif command == "change":
            print(change_contact(args, book))
        elif command == "phone":
            print(show_phone(args, book))
        elif command == "all":
            if not book.data:
                print("Address book is empty.")
            else:
                for name, record in book.data.items():
                    print(record)
        elif command == "add-birthday":
            print(add_birthday(args, book))
        elif command == "show-birthday":
            print(show_birthday(args, book))
        elif command == "birthdays":
            print(birthdays(args, book))
        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()