#closure
def create_store_validator(valid_formats):

    def validate(store):
        if store.format not in valid_formats:
            raise ValueError("Invalid store format")

        return True

    return validate

validate_store = create_store_validator(
    {"Medium", "Large", "small"}
)

validate_store(store1)