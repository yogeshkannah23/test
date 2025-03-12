// Copyright (c) 2025, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Enterprise Identification", {
	refresh(frm) {
        frm.fields_dict && Object.keys(frm.fields_dict).forEach(field => {
            if (field.df.read_only){
                make_read_only_jquery(field)
            }
            if (editableFields.includes(field)) {
            }
        });
	},
});


function make_read_only_jquery(field){
    
    $(document).ready(function () {
        read_only_sigici_field = field.fieldname
        label_text = field.label

        if (field.hasOwnProperty('translate')){
            label_text = field.translate
        }
        let sigiciDiv = $(`[data-fieldname="${read_only_sigici_field}"]`);
        if (sigiciDiv.length) {
            if (!sigiciDiv.find('label.control-label').html().trim()){
                let lable = sigiciDiv.find('label.control-label')
                lable.html(label_text)
            }
            sigiciDiv.removeClass('hide-control');
            sigiciDiv.find('.control-input').css('display', 'none');
            sigiciDiv.find('.control-input').css('display', 'none');
            sigiciDiv.find('.control-value').removeAttr('style');
        }
    });
}