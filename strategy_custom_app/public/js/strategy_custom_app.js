$(document).ready(function (){
   
    const currentPath = window.location.pathname;

    if (currentPath === "/app/home") {
        let sidebar_wrapper = $(".layout-side-section");
        sidebar_wrapper.toggle();
    }
    function hideElements(selector) {
        var currentUser = frappe.boot.user.name;


        if (currentUser !== 'Administrator') {
            var intervalId = setInterval(function () {
                var elements = document.querySelectorAll(selector);
                if (elements.length > 0) {
                    elements.forEach(function (el) {
                        el.style.display = 'none';
                    });
                    clearInterval(intervalId); 
                }
            }, 5); 
        }
    }

    const selectors = [

        'button[data-label="Edit"]',
        'button[data-label="Create%20Workspace"]'
    ];

    selectors.forEach(hideElements);

}
)
