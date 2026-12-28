const { PeerServer } = require('peer');
PeerServer({ host: '127.0.0.1', port: 9000, path: '/' });
console.log('peer server on 9000');
