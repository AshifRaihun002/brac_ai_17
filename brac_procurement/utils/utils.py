from datetime import date, datetime
from odoo import api, fields, models, _


def get_model_field_value(obj, field_path):
    """
    Traverse and get field values even for nested relational fields like
    Example:: `line_ids.product_id.name`.
    """
    fields_chain = field_path.split('.')
    current_value = obj

    for field_name in fields_chain:
        if isinstance(current_value, models.Model):
            # Handle One2many and Many2many fields
            if hasattr(current_value, field_name):
                next_value = getattr(current_value, field_name)
                if isinstance(next_value, (list, models.Model)):
                    if len(next_value) > 0 and isinstance(next_value[0], models.Model):
                        # If the field is a One2many or Many2many relation, recursively get the value
                        current_value = ', '.join([
                            str(get_model_field_value(
                                record, '.'.join(fields_chain[fields_chain.index(field_name) + 1:])
                            )) for record in next_value
                        ])
                        break
                    else:
                        # Handle non-model list fields, if necessary
                        current_value = ', '.join(map(str, next_value))
                else:
                    current_value = next_value
            else:
                current_value = ''
                break
        elif hasattr(current_value, field_name):
            current_value = getattr(current_value, field_name)
        else:
            current_value = ''
            break

    # Check if the final value is a date or datetime, and format it
    if isinstance(current_value, (date, datetime)):
        current_value = current_value.strftime('%Y-%m-%d %I:%M %p')

    return current_value
