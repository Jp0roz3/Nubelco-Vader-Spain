odoo.define('many2many_tags_link.fields', function (require) {
    "use strict";

    var registry = require('web.field_registry');
    var rel_fields = require('web.relational_fields');

    var FieldMany2ManyTagsLink = rel_fields.FieldMany2ManyTags.extend({
        get_badge_id: function (el) {
            if ($(el).hasClass('badge')) return $(el).data('id');
            return $(el).closest('.badge').data('id');
        },
        events: _.extend({}, rel_fields.FieldMany2ManyTags.prototype.events, {
            'click .badge': function (e) {
                e.stopPropagation();
                var self = this;
                var record_id = this.get_badge_id(e.target);
                this.do_action({
                    type: 'ir.actions.act_window',
                    name: self.field.string,
                    res_model: self.field.relation,
                    res_id: record_id,
                    views: [[false, 'form']],
                    target: 'current'
                });
            }
        })
    });
    registry.add('many2many_tags_link', FieldMany2ManyTagsLink);

    return {
        FieldMany2ManyTagsLink: FieldMany2ManyTagsLink
    };
});
