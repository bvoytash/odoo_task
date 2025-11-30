{
    "name": "Sale Blanket Auto Split",
    "summary": "Automatically apply blanket contracts on sale orders",
    "version": "17.0.1.0.0",
    "author": "Borislav Voytash",
    "website": "https://example.com",
    "license": "LGPL-3",
    "depends": ["sale"],
    "data": [
        "security/ir.model.access.csv",
        "views/sale_blanket_contract_views.xml",
        "views/sale_order_views.xml",
    ],
    "installable": True,
    "application": False,
}