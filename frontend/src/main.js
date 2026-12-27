import Vue from 'vue';
import App from './App.vue';
import axios from 'axios';
import VueAxios from 'vue-axios';
import VCalendar from 'v-calendar';

import './assets/main.css';

// Components cache the token, so always send the current one after a refresh
axios.interceptors.request.use((config) => {
  if (config.headers.has('Authorization')) {
    config.headers.set('Authorization', `Bearer ${localStorage.getItem('access')}`);
  }
  return config;
});

Vue.use(VueAxios, axios);
Vue.use(VCalendar);

new Vue({
  render: (h) => h(App)
}).$mount('#app');
