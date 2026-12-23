# Intent & Slot Schema (FROZEN CONTRACT)

This is a shared contract: update this file and `api-contract.md` together whenever an intent or slot changes.

## Intents
search_food, refine_search, select_option, set_quantity, confirm_order, choose_payment, confirm_address, track_order, cancel, repeat_last_order, unknown

## Slots
| Slot | Meaning |
|---|---|
| dish | food item requested |
| quantity | number of plates/items |
| budget | maximum total in INR |
| cuisine | cuisine preference |
| diet | veg / non-veg |
| restaurant | chosen restaurant |
| payment_mode | upi / cod |
| language | detected or chosen language |

## Languages
en, hi, kn (core); ta, te (stretch); mixed (code-mixed)
