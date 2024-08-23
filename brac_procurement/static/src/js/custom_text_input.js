odoo.define('brac_procurement.CustomTextInput', function (require) {
    "use strict";

    var AbstractField = require('web.AbstractField');
    var core = require('web.core');
    var Dialog = require('web.Dialog');

    var CustomTextInput = AbstractField.extend({
        events: {
            'click': '_onClick',
        },

        _onClick: function () {
            var self = this;
            new Dialog(this, {
                title: 'Enter Text',
                buttons: [
                    {
                        text: 'Submit',
                        classes: 'btn-primary',
                        close: true,
                        click: function () {
                            var inputText = this.$el.find('textarea').val();
                            self._rpc({
                                model: 'req.approval.history',
                                method: 'your_method',
                                args: [self.record.id, inputText],
                            });
                        },
                    },
                    {
                        text: 'Cancel',
                        close: true,
                    },
                ],
                $content: $('<textarea/>', {
                    placeholder: 'Enter text here...',
                    css: {
                        width: '100%',
                        height: '100px',
                    },
                }),
            }).open();
        },
    });

    core.form_widget_registry.add('custom_text_input', CustomTextInput);

    return CustomTextInput;
});
