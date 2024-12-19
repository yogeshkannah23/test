
frappe.listview_settings['Enterprise'] = {
     onload(listview) {
          hide_menu()
     }
}

hide_menu = () =>{
     if (!check_admin_user()){
         $('.menu-btn-group').css({
             'display': 'none'
         })
         $('[data-label="Ajouter Entreprise"]').css({
          'display': 'none'
         })
         $('[data-label="Add Enterprise"]').css({
          'display': 'none'
         })
     }
 }
 
 check_admin_user = () => {
     return frappe.user_roles.includes('Survey Admin') || frappe.session.user == 'Administrator'
 }