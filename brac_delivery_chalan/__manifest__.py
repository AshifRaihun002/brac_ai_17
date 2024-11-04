{
    'name': 'Brac Delivery Chalan',
    'version': '17.0.0.1',
    'category': 'Purchases',
    'summary': 'Custom Purchase Report',
    'depends': ['stock'],
    'data': [
        'report/stock_chalan_report.xml',
        'report/stock_chalan_report_template.xml',
        'views/inherit_stock_picking_view_form.xml'
    ],
    'installable': True,
}
