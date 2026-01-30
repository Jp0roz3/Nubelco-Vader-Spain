odoo.define('sensovader.switch_company', function (require) {

    var SwitchCompanyMenu = require('web.SwitchCompanyMenu');
    var session = require('web.session');

    SwitchCompanyMenu.include({
        /**
     * @private
     * @param {MouseEvent|KeyEvent} ev
     */
        _onSwitchCompanyClick: function (ev) {
            if (ev.type == 'keydown' && ev.which != $.ui.keyCode.ENTER && ev.which != $.ui.keyCode.SPACE) {
                return;
            }
            ev.preventDefault();
            ev.stopPropagation();
            var dropdownItem = $(ev.currentTarget).parent();
            var dropdownMenu = dropdownItem.parent();
            let dropdown_item_i = dropdownItem.find('i.fa');
            var companyID = dropdownItem.data('company-id');
            // var allowed_company_ids = this.allowed_company_ids;
            if (dropdown_item_i.length) {
                // 1 enabled company: Stay in single company mode
                // if (this.allowed_company_ids.length === 1) {
                    /* Always active one company*/
                    if (this.isMobile) {
                        dropdownMenu = dropdownMenu.parent();
                    }
                    dropdownMenu.find('.fa-check').removeClass('fa-check');
                    dropdown_item_i.addClass('fa-check');
                    // dropdownMenu.find('.fa-check-square').removeClass('fa-check-square').addClass('fa-square-o');
                    // dropdownItem.find('.fa-square-o').removeClass('fa-square-o').addClass('fa-check-square');
                    // allowed_company_ids = [companyID];
                // } 
                // else { // Multi company mode
                    // allowed_company_ids.push(companyID);
                    // dropdownItem.find('.fa-square-o').removeClass('fa-square-o').addClass('fa-check-square');
                // }
            }
            $(ev.currentTarget).attr('aria-pressed', 'true');
            // session.setCompanies(companyID, allowed_company_ids);
            session.setCompanies(companyID, [companyID]);
        },

        //--------------------------------------------------------------------------
        // Handlers
        //--------------------------------------------------------------------------

        /**
         * @private
         * @param {MouseEvent|KeyEvent} ev
         */
        _onToggleCompanyClick: function (ev) {
            if (ev.type == 'keydown' && ev.which != $.ui.keyCode.ENTER && ev.which != $.ui.keyCode.SPACE) {
                return;
            }
            ev.preventDefault();
            ev.stopPropagation();
            let dropdown = $(ev.currentTarget);
            let dropdownItem = dropdown.parent();
            let dropdown_i = dropdownItem.find('i.fa');
            var companyID = dropdownItem.data('company-id');
            var allowed_company_ids = this.allowed_company_ids;
            var current_company_id = allowed_company_ids[0];
            if (dropdown_i.length) {
                allowed_company_ids.push(companyID);
                dropdownItem.find('.fa-check').removeClass('fa-check')
                dropdown_i.addClass('fa-check');
                dropdown.attr('aria-checked', 'true');
            }
            // if (dropdownItem.find('.fa-square-o').length) {
            //     allowed_company_ids.push(companyID);
            //     dropdownItem.find('.fa-square-o').removeClass('fa-square-o').addClass('fa-check-square');
            //     $(ev.currentTarget).attr('aria-checked', 'true');
            // } 
            // else {
            //     allowed_company_ids.splice(allowed_company_ids.indexOf(companyID), 1);
            //     dropdownItem.find('.fa-check-square').addClass('fa-square-o').removeClass('fa-check-square');
            //     $(ev.currentTarget).attr('aria-checked', 'false');
            // }
            // session.setCompanies(current_company_id, allowed_company_ids);
            session.setCompanies(current_company_id, [companyID]);
        },
    });

    return SwitchCompanyMenu;
});