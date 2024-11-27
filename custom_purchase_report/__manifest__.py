{
    'name': 'Custom Purchase Report',
    'version': '17.0.0.1',
    'category': 'Purchases',
    'summary': 'Custom Purchase Report',
    'depends': ['purchase','account'],
    'data': [
        'reports/purchase_report_template.xml',
        'views/inherit_purchase_order_report.xml',
    ],
    'installable': True,
}
