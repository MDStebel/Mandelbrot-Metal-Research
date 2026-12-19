const sharp = require("sharp");
(async()=>{
 const base=sharp(__dirname+'/error-map.svg');
 await base.clone().withMetadata({density:300}).png().toFile(__dirname+'/error-map.png');
 await base.clone().resize(680).png().toFile(__dirname+'/error-map-preview.png');
})();
