$(document).ready(function (){
   
    const currentPath = window.location.pathname;

    if (currentPath === "/app/home") {
        let sidebar_wrapper = $(".layout-side-section");
        sidebar_wrapper.toggle();
        setTimeout(() => {
            document.querySelector('.custom-actions').classList.add('hide');
            const element = document.querySelector('[data-label="modifier"]');
            if (element) {
                element.classList.add('hide');
            }
        }, 60000);
    }
    
}
)
