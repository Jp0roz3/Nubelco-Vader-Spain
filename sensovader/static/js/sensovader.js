odoo.define('sensovader.SVUR', function (require) {
    "use strict";

    var basicFields = require('web.basic_fields');
    // var widget_registry = require('web.widget_registry');
    var registry = require('web.field_registry');

    var svur_field = basicFields.InputField.extend({

        _renderReadonly: function () {
            if (this.value) {
                var new_value = this.value.match(/.{1,2}/g) || [];
                this.$el.text(new_value.join(' '));
            }
        },
    });

    // widget_registry.add('svur_field', svur_field);
    registry.add('svur_field', svur_field)

    return {
        'SVUR_Field': svur_field,
    }
});