// menu.js - Pure JavaScript
(function() {
    'use strict';
    
    function ready(fn) {
        if (document.readyState !== 'loading') {
            fn();
        } else {
            document.addEventListener('DOMContentLoaded', fn);
        }
    }
    
    ready(function() {
        // Находим заголовок
        var title = document.querySelector('h1') || document.querySelector('h2');
        if (!title) return;
        
        // Создаём мобильный хедер
        var header = document.createElement('div');
        header.className = 'mobile-header';
        header.innerHTML = 
            '<span class="mobile-title">' + title.textContent + '</span>' +
            '<button class="burger-btn" aria-label="Меню">' +
                '<span></span><span></span><span></span>' +
            '</button>';
        
        var mainNav = document.querySelector('.main-nav');
        if (!mainNav) return;
        
        mainNav.insertBefore(header, mainNav.firstChild);
        
        // Скрываем заголовок на мобильном
        if (window.innerWidth <= 768) {
            title.style.display = 'none';
        }
        
        // Обработчик бургера
        var burgerBtn = header.querySelector('.burger-btn');
        var navList = document.querySelector('.nav-list');
        
        if (burgerBtn && navList) {
            burgerBtn.addEventListener('click', function(e) {
                e.stopPropagation();
                e.preventDefault();
                
                this.classList.toggle('active');
                navList.classList.toggle('open');
                
                var isActive = this.classList.contains('active');
                this.setAttribute('aria-expanded', isActive);
            }, true);
        }
        
        // Клик вне меню
        document.addEventListener('click', function(e) {
            if (!mainNav.contains(e.target)) {
                if (burgerBtn) burgerBtn.classList.remove('active');
                if (navList) navList.classList.remove('open');
                document.querySelectorAll('.has-dropdown').forEach(function(d) {
                    d.classList.remove('open');
                });
            }
        });

        // Клик по заголовку открывает/закрывает меню
        $(header).on('click', '.mobile-title', function() {
            if (window.innerWidth <= 768) {
                $(burgerBtn).toggleClass('active');
                $(navList).toggleClass('open');
                $('.has-dropdown').removeClass('open');
            }
        });
        
        mainNav.addEventListener('click', function(e) {
            e.stopPropagation();
        });
        
        // Выпадающее меню на мобильном
        document.querySelectorAll('.has-dropdown > .nav-link').forEach(function(link) {
            link.addEventListener('click', function(e) {
                if (window.innerWidth <= 768) {
                    e.preventDefault();
                    e.stopPropagation();
                    
                    var parent = this.parentElement;
                    var wasOpen = parent.classList.contains('open');
                    
                    document.querySelectorAll('.has-dropdown').forEach(function(d) {
                        d.classList.remove('open');
                    });
                    
                    if (!wasOpen) {
                        parent.classList.add('open');
                    }
                }
            });
        });
        
        // Клик по ссылкам
        document.querySelectorAll('.nav-link, .dropdown-link').forEach(function(link) {
            link.addEventListener('click', function(e) {
                var href = this.getAttribute('href');
                if (href && href !== '#' && href !== '') return;
                if (this.parentElement.classList.contains('has-dropdown') && window.innerWidth <= 768) return;
                
                e.preventDefault();
                
                document.querySelectorAll('.nav-link, .dropdown-link').forEach(function(l) {
                    l.classList.remove('active');
                });
                this.classList.add('active');
                
                if (window.innerWidth <= 768) {
                    if (burgerBtn) burgerBtn.classList.remove('active');
                    if (navList) navList.classList.remove('open');
                    document.querySelectorAll('.has-dropdown').forEach(function(d) {
                        d.classList.remove('open');
                    });
                }
            });
        });
        
        // Ресайз
        var resizeTimer;
        window.addEventListener('resize', function() {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(function() {
                if (window.innerWidth > 768) {
                    title.style.display = '';
                    if (header.parentNode) {
                        header.parentNode.removeChild(header);
                    }
                    if (navList) navList.classList.remove('open');
                    if (burgerBtn) burgerBtn.classList.remove('active');
                }
            }, 200);
        });
        
        // Клавиатура
        if (burgerBtn) {
            burgerBtn.addEventListener('keydown', function(e) {
                if (e.key === 'Escape' || e.key === 'Tab') {
                    this.classList.remove('active');
                    if (navList) navList.classList.remove('open');
                    document.querySelectorAll('.has-dropdown').forEach(function(d) {
                        d.classList.remove('open');
                    });
                }
            });
        }
    });
})();
