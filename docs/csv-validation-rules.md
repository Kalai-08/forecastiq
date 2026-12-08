# CSV validation rules

Upload file must follow this format:

date,product,units_sold
2025-01-01,Milk,23

## File rules
| Rule | Detail |
|---|---|
| Header | Exactly `date,product,units_sold` |
| Encoding | UTF-8, comma separated |
| Max size | TODO (decide with Koshika, e.g. 5 MB) |
| Max rows | TODO (e.g. 100,000) |

## Column rules
| Column | Rule | Error message |
|---|---|---|
| date | YYYY-MM-DD, valid date | Row N: invalid date 'x' |
| product | Not empty | Row N: product is empty |
| units_sold | Integer >= 0 | Row N: units_sold must be an integer >= 0 |

## Row rules
- One row per date + product (no duplicates).

## Later (not MVP)
- Missing dates in a product's history
- Outliers (very large values)