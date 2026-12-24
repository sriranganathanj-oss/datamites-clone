"use strict";
$(document).ready(function() {
    $('.home-course-carousel,.all-course-page-carousel,.blog-carousel-section').owlCarousel({ loop: false, responsiveClass: true, smartSpeed: 850, navText: ["<i class='fa fa-angle-left'></i>", "<i class='fa fa-angle-right'></i>"], responsive: { 0: { items: 1, margin: 15, nav: false, dots: true, }, 767: { items: 2, margin: 30, nav: true, dots: false, }, 991: { items: 3, margin: 30, nav: true, dots: false, }, 1200: { items: 4, margin: 0, nav: true, dots: false, } } });
    $('#testmonials-carousel').owlCarousel({ loop: false, smartSpeed: 850, responsiveClass: true, nav: true, navText: ["<i class='fa fa-angle-left'></i>", "<i class='fa fa-angle-right'></i>"], responsive: { 0: { items: 1, nav: false, dots: true, margin: 10, }, 600: { items: 1, nav: false, dots: true, margin: 15, }, 1000: { items: 2, dots: false, margin: 40, } } });
    $('#clients').owlCarousel({ loop: true, nav: false, dots: true, smartSpeed: 850, autoplay: true, autoplayTimeout: 3000, responsiveClass: true, autoplayHoverPause: false, responsive: { 0: { items: 2, margin: 50, }, 600: { items: 3, margin: 30, }, 1000: { items: 5, margin: 40, } } })
    $('.modal').on('hidden.bs.modal', function() { var $this = $(this).find('iframe'),
            tempSrc = $this.attr('src');
        $this.attr('src', "");
        $this.attr('src', tempSrc); });
    $(window).scroll(function() { if ($(this).scrollTop() > 500) { $(".scroll-to-top").fadeIn(400); } else { $(".scroll-to-top").fadeOut(400); } });
    $(".scroll-to-top").on('click', function(event) { event.preventDefault();
        $("html, body").animate({ scrollTop: 0 }, 600); });
});
function openNav() { document.getElementById("search_nav").style.width = "100%"; }
function closeNav() { document.getElementById("search_nav").style.width = "0%"; }
$('.close-box').on("click", function() { $(this).parentsUntil('.row').slideToggle(); return false; });
$("#toggle-navlink").click(function() { $("#dro-dwn1").toggle(); });
$("#drp-dwn-link1").click(function() { $("#dro-dwn2").toggle(); });
$("#drp-dwn-link2").click(function() { $("#dro-dwn3").toggle(); });