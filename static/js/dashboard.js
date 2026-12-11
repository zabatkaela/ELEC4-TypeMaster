'use strict';
const dashboardClasses=document.getElementById('dashboard-classes');
if(dashboardClasses)window.paginate(Array.from(dashboardClasses.children),document.getElementById('dashboard-pages'),rows=>dashboardClasses.replaceChildren(...rows));
