$(document).ready(function (){
    hide_action_button_help_me()
    // hide_create_workspace_and_edit()
    hide_dashboard_menu()
    hide_dashboard_chart_menu_dropdown()
    hide_pagination_2500()
    full_width_container()
});

function full_width_container() {
    $(document).ready(function() {
        let fullwidth = JSON.parse(localStorage.container_fullwidth || "true");
        localStorage.container_fullwidth = fullwidth;
        $(document.body).toggleClass("full-width", fullwidth);
    });
}
function hide_pagination_2500() {
    const observer = new MutationObserver((mutationsList) => {
        for (const mutation of mutationsList) {
            if (mutation.type === 'childList') {
                $('button[data-value="2500"]').remove();
            }
        }
    });
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
    
}
frappe.router.on('change', function () {
    
    hide_action_button_help_me()
    // hide_create_workspace_and_edit()
    hide_dashboard_menu()
    hide_dashboard_chart_menu_dropdown()
});

function hide_action_button_help_me(){
    $(document).ready(function () {
        document.querySelectorAll('.actions-btn-group .btn').forEach(element => {
            element.style.backgroundColor = 'yellow !important'; // Example: Change the background color
        });
        $(document).on('click', '.actions-btn-group .btn', function() {
            
            $('.dropdown-divider.user-action').css({
                'display': 'none'
            })
            $('.grey-link.dropdown-item .menu-item-label[data-label="Help"]').closest('a').css({
                'display': 'none'
            })
        })

    })
    
}    

// function hide_create_workspace_and_edit(){
//     home_page_url = ['home', 'Workspaces/Home']
//     if (frappe.get_route()){
//         if (home_page_url.includes(frappe.get_route().join('/'))) {
//             setTimeout(() => {
//                 if (check_user_is_not_admin()) {
//                     document.querySelector('.custom-actions').classList.add('hide');
//                     const element = document.querySelector('[data-label="modifier"]');
//                     if (element) {
//                         element.classList.add('hide');
//                     }
//                     const element2 = document.querySelector('[data-label="New"]');
//                     if (element2) {
//                         element2.classList.add('hide');
//                     } 
//                 }
//             }, 25);
//             const observer = new MutationObserver((mutationsList) => {
//                 for (const mutation of mutationsList) {
//                     if (mutation.type === 'childList') {
//                         const button = document.querySelector('button[data-label="Create%20Workspace"]');
//                         const element = document.querySelector('[data-label="modifier"]');
//                         const element2 = document.querySelector('[data-label="New"]');
    
//                         if (button || element || element2) {
//                             if (check_user_is_not_admin()) {
//                                 document.querySelector('.custom-actions').classList.add('hide');
//                                 const element = document.querySelector('[data-label="modifier"]');
//                                 if (element) {
//                                     element.classList.add('hide');
//                                 }
//                                 const element2 = document.querySelector('[data-label="New"]');
//                                 if (element2) {
//                                     element2.classList.add('hide');
//                                 } 
//                             }
//                             observer.disconnect();
//                             break;
//                         }
//                     }
//                 }
//             });
//             observer.observe(document.body, { childList: true, subtree: true });
//         }
//     }
    
// }

function hide_dashboard_menu(){
    if (frappe.get_route()){
        if (frappe.get_route().join('/') === 'dashboard-view/Survey') {
            const observer = new MutationObserver((mutationsList, observer) => {
                const menuBtnGroup = document.querySelector('.menu-btn-group');
                if (menuBtnGroup) {
                    if (check_user_is_not_admin()) {
                        $('.menu-btn-group').css({
                            display: 'none'
                        })  
                        observer.disconnect();
                    }
                   
                }                
            });
            
            observer.observe(document.body, { childList: true, subtree: true });
        }
    }
}

function hide_dashboard_chart_menu_dropdown(){
    if (frappe.get_route()){
        if (frappe.get_route().join('/') === 'dashboard-view/Survey'){
            const observer = new MutationObserver((mutationList, observer) => {
                const menu_dashboard_chart = document.querySelector('.chart-actions.dropdown.pull-right');
                if (menu_dashboard_chart){
                    if (check_user_is_not_admin()) {
                        $('[data-action="action-edit"]').css({
                            display: 'none'
                        })
                        $('[data-action="action-list"]').css({
                            display: 'none'
                        })
                        observer.disconnect();
                    }
                }
            });
            observer.observe(document.body, {childList: true, subtree: true});
        }
    }
}

function check_user_is_not_admin(){
    var currentUser = frappe.boot.user.name;
    var is_survey_admin_user = frappe.user_roles.includes('Survey Admin')
    return !(currentUser == 'Administrator') | !is_survey_admin_user
}